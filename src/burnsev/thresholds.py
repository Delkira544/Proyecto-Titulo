"""Umbrales por combinación incendio-índice-estrato (HU-02.1, ADR-0006).

Dos métodos en paralelo sobre la distribución dentro del perímetro:

- Otsu multinivel (Otsu, 1979): cortes que maximizan la varianza entre clases.
- Mínimos de la densidad kernel gaussiana, con el ancho de banda inicial de la
  regla de Silverman (1986, ec. 3.31) ajustado hasta hallar n_clases - 1 mínimos.

Solo se procesan las combinaciones con decisión «multimodal» de la etapa 06
(HU-01.1); las unimodales siguen la vía de percentiles (ADR-0010). Los valores
se manejan en su escala original (dNBR y RdNBR con NBR en [-1, 1]) y toda la
aleatoriedad llega por una semilla explícita.
"""

import math
from collections.abc import Sequence
from typing import Any

import numpy as np
from numpy.typing import ArrayLike
from skimage.filters import threshold_multiotsu

from burnsev.multimodality import (
    FloatArray,
    clip_to_percentiles,
    kde_curve,
    rule_of_thumb_bandwidth,
    seed_for,
    subsample,
)

ESTADO_OK = "ok"
ESTADO_NO_ALCANZADO = "no_alcanzado"


def multiotsu_thresholds(
    values: ArrayLike, *, n_classes: int, nbins: int
) -> FloatArray:
    """Umbrales de Otsu multinivel sobre una serie 1D de valores flotantes.

    Envoltura de skimage.filters.threshold_multiotsu sobre el histograma de nbins
    clases. Devuelve n_classes - 1 cortes ascendentes en las unidades del índice;
    al ser datos flotantes, la resolución de cada corte es (máx - mín) / nbins.
    Determinista: no requiere semilla. Fuente: Otsu (1979); la extensión
    multinivel es la implementada por scikit-image (Liao et al., 2001
    [POR VERIFICAR]).

    Parámetros: values, serie 1D finita; n_classes >= 2; nbins >= n_classes.
    """
    x = np.asarray(values, dtype=np.float64)
    if x.size < n_classes:
        raise ValueError(f"Se requieren al menos {n_classes} valores y hay {x.size}")
    if float(x.max() - x.min()) <= 0.0:
        raise ValueError("Serie constante: no hay umbral que calcular")
    return np.asarray(
        threshold_multiotsu(image=x, classes=n_classes, nbins=nbins),
        dtype=np.float64,
    )


def kde_minima(
    values: FloatArray, bandwidth: float, n_points: int
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Densidad kernel gaussiana y sus mínimos locales entre las modas extremas.

    Devuelve (rejilla, densidad, posiciones de los mínimos). Solo cuenta mínimos
    estrictamente entre la primera y la última moda, para ignorar artefactos de
    borde de la rejilla. Mismo kernel y parametrización que kde_curve (etapa 06):
    gaussiano con ancho de banda absoluto en unidades del índice.
    """
    grid, dens, modes = kde_curve(values, bandwidth, n_points)
    inner = dens[1:-1]
    valleys = (inner < dens[:-2]) & (inner < dens[2:])
    minima = grid[1:-1][valleys]
    if modes.size < 2:
        return grid, dens, minima[:0]
    keep = (minima > modes[0]) & (minima < modes[-1])
    return grid, dens, minima[keep]


def search_bandwidth_for_minima(
    values: FloatArray,
    *,
    n_minima: int,
    factor_range: Sequence[float],
    n_factors: int,
    n_points: int,
) -> dict[str, Any]:
    """Ajusta el ancho de banda hasta que el KDE tenga n_minima mínimos (ADR-0006).

    Parte de h0 = regla de Silverman (1986, ec. 3.31) y evalúa h = factor · h0
    para factores en una rejilla geométrica dentro de factor_range. Entre los
    factores que logran exactamente n_minima mínimos se elige el más cercano a 1
    (el h más próximo al de Silverman), lo que hace la respuesta única. Se usa un
    barrido y no una bisección porque la rejilla discreta de n_points puede romper
    la monotonía local del conteo de modas. Si ningún factor lo logra, el estado
    es «no_alcanzado» y los mínimos quedan NaN: nunca se inventa un umbral.

    Advertencia: con factores < 1 el sub-suavizado puede fabricar mínimos de
    ruido en series poco estructuradas; por eso esta búsqueda solo se aplica a
    combinaciones ya declaradas multimodales (etapa 06) y factor_h queda
    registrado en la tabla para revisar los casos lejanos de 1.

    Devuelve {'estado', 'h_silverman', 'h', 'factor', 'minima'}; 'minima' siempre
    tiene n_minima posiciones (NaN si el estado no es «ok»).
    """
    low, high = float(factor_range[0]), float(factor_range[1])
    if not 0.0 < low < high:
        raise ValueError(f"Rango de factores inválido: {factor_range}")
    h0 = rule_of_thumb_bandwidth(values)
    best: dict[str, Any] | None = None
    for factor in np.geomspace(low, high, n_factors):
        _, _, minima = kde_minima(values, float(factor) * h0, n_points)
        if minima.size != n_minima:
            continue
        if best is None or abs(math.log(factor)) < abs(math.log(best["factor"])):
            best = {"factor": float(factor), "minima": minima}
    if best is None:
        return {
            "estado": ESTADO_NO_ALCANZADO,
            "h_silverman": h0,
            "h": float("nan"),
            "factor": float("nan"),
            "minima": np.full(n_minima, np.nan),
        }
    return {
        "estado": ESTADO_OK,
        "h_silverman": h0,
        "h": best["factor"] * h0,
        "factor": best["factor"],
        "minima": best["minima"],
    }


def build_threshold_tasks(
    pixels: Any,
    decisions: Any,
    *,
    zone: str,
    min_pixels: int,
    base_seed: int,
    kwargs: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Arma una tarea por combinación incendio-índice-estrato multimodal.

    decisions es la tabla de la etapa 06 (multimodalidad_por_incendio.csv); solo
    sus filas con decision_final == 'multimodal' generan tareas. pixels es la
    tabla de valores de píxel, filtrada a zona == zone. La semilla de cada tarea
    se deriva con seed_for(base_seed, fire_id, estrato, indice), igual que en la
    etapa 06. Devuelve (tareas, omitidas): las combinaciones con menos de
    min_pixels píxeles no generan tarea y quedan en la segunda lista.
    """
    multimodal = decisions[decisions["decision_final"] == "multimodal"]
    inside = pixels[pixels["zona"] == zone]
    groups = {
        (str(fire_id), str(stratum)): part
        for (fire_id, stratum), part in inside.groupby(
            ["fire_id", "estrato"], observed=True
        )
    }
    tasks: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for row in multimodal.itertuples(index=False):
        key = {
            "fire_id": str(row.fire_id),
            "estrato": str(row.estrato),
            "indice": str(row.indice),
        }
        part = groups.get((key["fire_id"], key["estrato"]))
        if part is None or len(part) < min_pixels:
            skipped.append({**key, "n_pixeles": 0 if part is None else len(part)})
            continue
        seed = seed_for(base_seed, *key.values())
        tasks.append(
            {
                "key": key,
                "values": part[key["indice"]].to_numpy(dtype=np.float64),
                "kwargs": {**kwargs, "seed": seed},
            }
        )
    return tasks, skipped


def run_threshold_task(task: dict[str, Any]) -> list[dict[str, Any]]:
    """Calcula Otsu y KDE para una combinación y devuelve las filas largas.

    Función de nivel de módulo para usar con procesos. Por tarea: recorte por
    percentiles (mismo pretratamiento que la etapa 06), Otsu sobre todos los
    valores recortados y búsqueda del ancho de banda sobre una submuestra con la
    semilla de la tarea. Devuelve una fila por método y corte (corte_k 1..n-1).
    """
    key = task["key"]
    kw = task["kwargs"]
    n_classes: int = kw["n_classes"]
    x = clip_to_percentiles(task["values"], kw["clip_pct"])
    base = {**key, "n_clases": n_classes, "n_pixeles": int(x.size)}

    otsu = multiotsu_thresholds(x, n_classes=n_classes, nbins=kw["nbins"])
    rows = [
        {
            **base,
            "metodo": "otsu_multinivel",
            "corte_k": k + 1,
            "umbral": float(cut),
            "estado": ESTADO_OK,
            "n_muestra": float("nan"),
            "nbins": kw["nbins"],
            "kernel": "",
            "h_silverman": float("nan"),
            "h_usado": float("nan"),
            "factor_h": float("nan"),
        }
        for k, cut in enumerate(otsu)
    ]

    rng = np.random.default_rng(kw["seed"])
    sample = subsample(x, kw["n_sample"], rng)
    found = search_bandwidth_for_minima(
        sample,
        n_minima=n_classes - 1,
        factor_range=kw["factor_range"],
        n_factors=kw["n_factors"],
        n_points=kw["n_points"],
    )
    rows += [
        {
            **base,
            "metodo": "kde_minimo",
            "corte_k": k + 1,
            "umbral": float(cut),
            "estado": found["estado"],
            "n_muestra": int(sample.size),
            "nbins": float("nan"),
            "kernel": "gaussiano",
            "h_silverman": float(found["h_silverman"]),
            "h_usado": float(found["h"]),
            "factor_h": float(found["factor"]),
        }
        for k, cut in enumerate(found["minima"])
    ]
    return rows
