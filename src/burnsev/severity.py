"""Clasificación de severidad por cortes (HU-03.2): funciones puras sobre arreglos.

Codificación común a todas las estrategias (uint8): 0 = sin dato, 1 = sin quemar,
2 = baja, 3 = moderada, 4 = alta. Con ``n`` cortes ascendentes la clase de un valor
es ``1 + (número de cortes <= valor)``: el valor igual al corte pasa a la clase
superior, como los rangos cerrados por abajo de Key y Benson (2006).
Los índices se manejan en su escala original (dNBR y RdNBR con NBR en [-1, 1]).
"""

import math
from collections.abc import Mapping, Sequence
from typing import Any, Final

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike, NDArray

from burnsev.multimodality import seed_for
from burnsev.regional import ESTADO_INSUFICIENTE
from burnsev.thresholds import ESTADO_OK

SIN_DATO: Final = 0
CLASES: Final = {"sin_quemar": 1, "baja": 2, "moderada": 3, "alta": 4}
# Miller y Thode (2007): RdNBR = dNBR(×1000) / sqrt(|NBR_pre/1000|)
# = 1000 · dNBR / sqrt(|NBR_pre|) con NBR en [-1, 1]: 1000 veces el del proyecto.
FACTOR_RDNBR_X1000: Final = 1000.0

ClassArray = NDArray[np.uint8]


def validate_cuts(cuts: Sequence[float], n_cuts: int | None = None) -> list[float]:
    """Cortes finitos y estrictamente crecientes (y, si se pide, de largo ``n_cuts``).

    Raises:
        ValueError: si no cumplen.
    """
    out = [float(c) for c in cuts]
    if n_cuts is not None and len(out) != n_cuts:
        raise ValueError(f"Se esperaban {n_cuts} cortes y hay {len(out)}")
    if not out or not all(math.isfinite(c) for c in out):
        raise ValueError(f"Cortes no finitos o vacíos: {out}")
    if any(b <= a for a, b in zip(out, out[1:], strict=False)):
        raise ValueError(f"Los cortes deben ser estrictamente crecientes: {out}")
    return out


def classify_by_cuts(values: ArrayLike, cuts: Sequence[float]) -> ClassArray:
    """Clase 1..len(cuts)+1 por valor; NaN → ``SIN_DATO``.

    El ``nodata`` del ráster debe convertirse a NaN antes de llamar.
    """
    x = np.asarray(values, dtype=np.float64)
    edges = validate_cuts(cuts)
    out = (np.digitize(x, edges, right=False) + 1).astype(np.uint8)
    out[~np.isfinite(x)] = SIN_DATO
    return out


def classify_stratified(
    values: NDArray,
    strata: NDArray,
    cuts_by_stratum: Mapping[int, Sequence[float] | None],
) -> ClassArray:
    """Aplica los cortes de cada estrato (código entero); sin cortes → ``SIN_DATO``."""
    if values.shape != strata.shape:
        raise ValueError(f"Formas distintas: {values.shape} != {strata.shape}")
    out = np.full(values.shape, SIN_DATO, dtype=np.uint8)
    for code, cuts in cuts_by_stratum.items():
        if cuts is None:
            continue
        mask = strata == code
        out[mask] = classify_by_cuts(values[mask], cuts)
    return out


def rdnbr_cuts_to_project_scale(cuts_x1000: Sequence[float]) -> list[float]:
    """Cortes de RdNBR de Miller y Thode (2007) → escala del proyecto.

    Los cortes publicados vienen de un RdNBR con numerador en NBR×1000 y raíz de
    |NBR_pre| sin escalar, por lo que equivalen a 1000 veces el RdNBR del proyecto
    (NBR en [-1, 1]); se divide por 1000. Fuente: Miller y Thode (2007), ecuación
    de RdNBR, p. 73.
    """
    return [float(c) / FACTOR_RDNBR_X1000 for c in cuts_x1000]


def regional_cuts(
    table: pd.DataFrame, indice: str, estrato: str, metodo: str, n_cuts: int
) -> tuple[list[float] | None, str]:
    """Cortes regionales (medianas) de una combinación, o ``None`` y la causa.

    Usa ``umbral_regional_por_corte.csv``. Descarta la combinación si falta algún
    corte, alguno es ``insuficiente`` o no finito, o si el orden no es creciente.
    La inestabilidad (CV) no excluye (decisión del usuario, HU-03.2).
    """
    part = pd.DataFrame(
        table[
            (table["indice"] == indice)
            & (table["estrato"] == estrato)
            & (table["metodo"] == metodo)
        ]
    ).sort_values("corte_k")
    if part.empty:
        return None, "sin_umbral_regional"
    if len(part) != n_cuts or list(part["corte_k"]) != list(range(1, n_cuts + 1)):
        return None, "cortes_incompletos"
    if (part["estado_corte"] == ESTADO_INSUFICIENTE).any():
        return None, "insuficiente"
    cuts = part["mediana"].to_numpy(dtype=float)
    if not np.isfinite(cuts).all():
        return None, "no_finito"
    if (np.diff(cuts) <= 0).any():
        return None, "orden_roto"
    return [float(c) for c in cuts], "ok"


def adhoc_cuts(
    table: pd.DataFrame,
    fire_id: str,
    indice: str,
    estrato: str,
    metodo: str,
    n_cuts: int,
) -> tuple[list[float] | None, str]:
    """Cortes ad hoc (``umbrales_adhoc_evento.csv``) de una combinación, o la causa.

    Queda sin cortes si falta alguno, el estado no es ``ok`` (p. ej. KDE
    ``no_alcanzado``), no es finito o el orden no es creciente.
    """
    part = pd.DataFrame(
        table[
            (table["fire_id"] == fire_id)
            & (table["indice"] == indice)
            & (table["estrato"] == estrato)
            & (table["metodo"] == metodo)
        ]
    ).sort_values("corte_k")
    if part.empty:
        return None, "sin_umbral_adhoc"
    if len(part) != n_cuts or list(part["corte_k"]) != list(range(1, n_cuts + 1)):
        return None, "cortes_incompletos"
    if (part["estado"] != ESTADO_OK).any():
        return None, "no_alcanzado"
    cuts = part["umbral"].to_numpy(dtype=float)
    if not np.isfinite(cuts).all():
        return None, "no_finito"
    if (np.diff(cuts) <= 0).any():
        return None, "orden_roto"
    return [float(c) for c in cuts], "ok"


def build_adhoc_tasks(
    pixels: pd.DataFrame,
    index_names: Sequence[str],
    *,
    zone: str,
    min_pixels: int,
    base_seed: int,
    kwargs: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Una tarea de umbral por AOI (``fire_id``), estrato e índice del propio evento.

    ``pixels`` es la tabla de ``extract_pixels`` de todas las AOI; se usa la zona
    ``zone``. Sin filtro de multimodalidad. La semilla de cada tarea es
    ``seed_for(base_seed, fire_id, estrato, indice)``, igual que en la etapa 07.
    Devuelve (tareas, omitidas por tener menos de ``min_pixels`` píxeles).
    """
    inside = pixels[pixels["zona"] == zone]
    tasks: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for keys, part in inside.groupby(["fire_id", "estrato"], observed=True):
        fire_id, stratum = keys  # type: ignore[misc]  # clave de dos columnas
        for indice in index_names:
            key = {"fire_id": str(fire_id), "estrato": str(stratum), "indice": indice}
            if len(part) < min_pixels:
                skipped.append({**key, "n_pixeles": len(part)})
                continue
            tasks.append(
                {
                    "key": key,
                    "values": np.asarray(part[indice], dtype=np.float64),
                    "kwargs": {
                        **kwargs,
                        "seed": seed_for(base_seed, *key.values()),
                    },
                }
            )
    return tasks, skipped
