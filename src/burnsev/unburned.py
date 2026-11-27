"""Contraste del corte 1 con la zona no quemada (funciones puras).

Key y Benson (2006) proponen muestrear píxeles no quemados: la media indica el
sesgo respecto de cero y dos desviaciones estándar marcan aproximadamente el
intervalo del 95 % de la clase sin quemar. Aquí ``media + k·desv`` se reporta
junto al corte 1 de cada método como contraste independiente: no fija ni ajusta
ningún umbral. La muestra es la zona «fuera» (buffer del perímetro), que puede
contener área quemada.
"""

from collections.abc import Mapping, Sequence
from typing import cast

import numpy as np
import pandas as pd

KEYS = ["estrato", "indice"]


def unburned_stats(
    pixels: pd.DataFrame,
    index_names: Sequence[str],
    *,
    zone: str,
    n_sd: float,
    min_pixels: int,
) -> pd.DataFrame:
    """Media, desviación y ``media + n_sd·desv`` por incendio, estrato e índice.

    ``pixels`` es la tabla de ``extract_pixels``. Usa todos los valores finitos de
    la zona ``zone``, sin recorte. Los grupos con menos de ``min_pixels`` píxeles
    se omiten. ``desv`` es la desviación estándar muestral (ddof = 1), en la
    escala original del índice.
    """
    if n_sd <= 0 or min_pixels < 2:
        raise ValueError("n_sd debe ser > 0 y min_pixels >= 2")
    inside = pixels[pixels["zona"] == zone]
    rows = []
    for keys, group in inside.groupby(["fire_id", "estrato"], observed=True):
        fire_id, stratum = keys  # type: ignore[misc]  # clave de dos columnas
        for index in index_names:
            v = np.asarray(group[index], dtype=np.float64)
            v = v[np.isfinite(v)]
            if v.size < min_pixels:
                continue
            mean, sd = float(v.mean()), float(v.std(ddof=1))
            rows.append(
                {
                    "fire_id": str(fire_id),
                    "estrato": str(stratum),
                    "indice": index,
                    "n_pixeles": int(v.size),
                    "media": mean,
                    "desv": sd,
                    "limite_no_quemado": mean + n_sd * sd,
                }
            )
    columns = ["fire_id", *KEYS, "n_pixeles", "media", "desv", "limite_no_quemado"]
    return pd.DataFrame(rows, columns=columns)


def contrast_first_cut(
    stats: pd.DataFrame,
    per_fire: pd.DataFrame,
    regional: pd.DataFrame,
    international: Mapping[str, float],
    *,
    recommended_pixels: int,
) -> pd.DataFrame:
    """Resumen por estrato, índice y origen del corte 1 frente al límite no quemado.

    Orígenes: cada método de ``per_fire`` (umbrales de la etapa 07), cada método
    regional (``<método>_regional``) y los cortes ``internacional``. Para los
    umbrales por incendio la diferencia ``corte 1 - límite`` es pareada (mismo
    incendio); para regional e internacional el corte es único y se compara con el
    límite de cada incendio.
    """
    own = per_fire[(per_fire["corte_k"] == 1) & (per_fire["estado"] == "ok")]
    rows = []
    for keys, group in stats.groupby(KEYS):
        stratum, index = cast(tuple[str, str], keys)
        base = {
            "estrato": stratum,
            "indice": index,
            "n_incendios": len(group),
            "n_bajo_muestra_recomendada": int(
                (group["n_pixeles"] < recommended_pixels).sum()
            ),
            "media_no_quemado_mediana": float(np.median(group["media"])),
            "desv_no_quemado_mediana": float(np.median(group["desv"])),
            "limite_mediano": float(np.median(group["limite_no_quemado"])),
        }
        cuts: list[tuple[str, pd.DataFrame]] = []
        mine = pd.DataFrame(own[(own["estrato"] == stratum) & (own["indice"] == index)])
        for method, part in mine.groupby("metodo"):
            paired = group.merge(part[["fire_id", "umbral"]], on="fire_id")
            cuts.append((f"{method}_por_incendio", paired))
        reg = regional[
            (regional["estrato"] == stratum)
            & (regional["indice"] == index)
            & (regional["corte_k"] == 1)
        ]
        for method, median in zip(reg["metodo"], reg["mediana"], strict=True):
            if np.isfinite(median):
                cuts.append((f"{method}_regional", group.assign(umbral=median)))
        if index in international:
            cuts.append(("internacional", group.assign(umbral=international[index])))
        for origin, paired in cuts:
            if paired.empty:
                continue
            cut = np.asarray(paired["umbral"], dtype=np.float64)
            diff = cut - np.asarray(paired["limite_no_quemado"], dtype=np.float64)
            rows.append(
                {
                    **base,
                    "origen_corte": origin,
                    "n_comparados": len(paired),
                    "corte1_mediano": float(np.median(cut)),
                    "diferencia_mediana": float(np.median(diff)),
                    "proporcion_corte_sobre_limite": float(np.mean(diff > 0)),
                }
            )
    return pd.DataFrame(rows)
