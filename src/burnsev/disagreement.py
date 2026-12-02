"""Desacuerdo entre mapas de severidad y diferencias entre umbrales (ADR-0029).

Descripción sin referencia externa: no mide exactitud ni decide nada.

- Matriz de cruce entre dos mapas de clases ordinales (1 sin quemar … 4 alta).
- Desacuerdo total D = 1 - sum(p_ii), de cantidad Q = 1/2 sum|p_i+ - p_+i| y de
  asignación A = sum min(p_i+ - p_ii, p_+i - p_ii), con D = Q + A. La
  descomposición es de Pontius y Millones (2011) [POR VERIFICAR]; aquí se prueba
  con ejemplos calculados a mano y con la identidad D = Q + A.
- Medidas ordinales propias: proporción de píxeles discordantes que difieren en
  una sola clase y diferencia media de clase.
"""

from collections.abc import Mapping, Sequence
from typing import Final

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike, NDArray

CLASSES: Final = (1, 2, 3, 4)
INTERNATIONAL: Final = "internacional"
INTERNATIONAL_METHOD: Final = "cortes_publicados"
STRATEGY_TOKEN: Final = {
    "internacional": "internacional",
    "regional": "regional",
    "ad_hoc": "adhoc",
}
TOLERANCE: Final = 1e-9


def map_name(index: str, strategy: str, method: str) -> str:
    """Nombre de la banda de un mapa: ``indice__estrategia__metodo``.

    Para la estrategia internacional el método es siempre el de los cortes
    publicados, sea cual sea el ``method`` pedido.
    """
    token = STRATEGY_TOKEN[strategy]
    used = INTERNATIONAL_METHOD if token == INTERNATIONAL else method
    return f"{index}__{token}__{used}"


def crosstab(
    first: ArrayLike, second: ArrayLike, classes: Sequence[int] = CLASSES
) -> NDArray[np.int64]:
    """Conteos de cruce: filas = clase del primer mapa, columnas = del segundo.

    Solo cuentan los píxeles con clase válida en **ambos** mapas (los demás, como
    el 0 de sin dato, se ignoran).

    Raises:
        ValueError: si los mapas tienen formas distintas o las clases no crecen.
    """
    a, b = np.asarray(first), np.asarray(second)
    if a.shape != b.shape:
        raise ValueError(f"Formas distintas: {a.shape} != {b.shape}")
    valid_classes = np.asarray(classes)
    if (np.diff(valid_classes) <= 0).any():
        raise ValueError(f"Las clases deben ser crecientes: {list(classes)}")
    keep = np.isin(a, valid_classes) & np.isin(b, valid_classes)
    size = len(valid_classes)
    ia = np.searchsorted(valid_classes, a[keep])
    ib = np.searchsorted(valid_classes, b[keep])
    flat = np.bincount(ia * size + ib, minlength=size * size)
    return flat.reshape(size, size).astype(np.int64)


def restrict_to_burned(counts: ArrayLike) -> NDArray[np.int64]:
    """Quita de la matriz los píxeles sin quemar en ambos mapas (celda 1-1)."""
    out = np.array(counts, dtype=np.int64)
    out[0, 0] = 0
    return out


def components(counts: ArrayLike) -> dict[str, float]:
    """Desacuerdo total, de cantidad y de asignación, y medidas ordinales.

    Args:
        counts: matriz cuadrada de conteos (filas: primer mapa; columnas: segundo).

    Returns:
        ``pixeles`` (total), ``discordantes``, ``desacuerdo_total``,
        ``desacuerdo_cantidad``, ``desacuerdo_asignacion``,
        ``proporcion_adyacentes`` (de los discordantes, los que difieren en una
        clase) y ``diferencia_media_clase`` (clase del segundo mapa menos la del
        primero, promedio de todos los píxeles). Con 0 píxeles todo es NaN.

    Raises:
        ValueError: si la matriz no es cuadrada o tiene valores negativos, o si
            D no coincide con Q + A.
    """
    c = np.asarray(counts, dtype=float)
    if c.ndim != 2 or c.shape[0] != c.shape[1]:
        raise ValueError(f"La matriz debe ser cuadrada: {c.shape}")
    if (c < 0).any():
        raise ValueError("Conteos negativos")
    n = float(c.sum())
    nan = float("nan")
    if n == 0:
        return {
            "pixeles": 0,
            "discordantes": 0,
            "desacuerdo_total": nan,
            "desacuerdo_cantidad": nan,
            "desacuerdo_asignacion": nan,
            "proporcion_adyacentes": nan,
            "diferencia_media_clase": nan,
        }
    p = c / n
    diagonal = np.diag(p)
    rows, cols = p.sum(axis=1), p.sum(axis=0)
    total = 1.0 - float(diagonal.sum())
    quantity = 0.5 * float(np.abs(rows - cols).sum())
    allocation = float(np.minimum(rows - diagonal, cols - diagonal).sum())
    if abs(total - (quantity + allocation)) > TOLERANCE:
        raise ValueError("D no coincide con Q + A")
    step = np.subtract(*np.indices(c.shape)[::-1])  # columna - fila
    off = c.copy()
    np.fill_diagonal(off, 0)
    discordant = float(off.sum())
    adjacent = float(off[np.abs(step) == 1].sum()) / discordant if discordant else nan
    return {
        "pixeles": int(n),
        "discordantes": int(discordant),
        "desacuerdo_total": total,
        "desacuerdo_cantidad": quantity,
        "desacuerdo_asignacion": allocation,
        "proporcion_adyacentes": adjacent,
        "diferencia_media_clase": float((c * step).sum() / n),
    }


def _rename(frame: pd.DataFrame, mapping: Mapping[str, str]) -> pd.DataFrame:
    """Copia de ``frame`` con las columnas renombradas según ``mapping``."""
    out = frame.copy()
    out.columns = pd.Index([mapping.get(str(c), str(c)) for c in frame.columns])
    return out


def threshold_differences(
    adhoc: pd.DataFrame,
    regional: pd.DataFrame,
    stability: pd.DataFrame,
    international: Mapping[str, Sequence[float]],
) -> pd.DataFrame:
    """Cortes de las tres estrategias lado a lado, con sus diferencias.

    Una fila por AOI (``fire_id``), estrato, índice, método y corte de la tabla
    ad hoc. Las diferencias se calculan en la escala del índice (NBR en [-1, 1]).
    ``dentro_iqr_*`` indica si un corte cae entre Q1 y Q3 de los umbrales por
    incendio de la calibración: es variación entre incendios, no un intervalo de
    confianza.

    Args:
        adhoc: ``fire_id, estrato, indice, metodo, corte_k, umbral, estado``.
        regional: ``indice, estrato, metodo, corte_k, mediana, q1, q3, iqr, cv,
            estado_corte``.
        stability: ``indice, estrato, metodo, corte_k, desv_rel_max``
            (leave-one-out).
        international: índice -> cortes en la escala del proyecto, en orden.

    Raises:
        ValueError: si faltan columnas.
    """
    key = ["indice", "estrato", "metodo", "corte_k"]
    needs = {
        "adhoc": (adhoc, {"fire_id", "umbral", "estado", *key}),
        "regional": (
            regional,
            {"mediana", "q1", "q3", "iqr", "cv", "estado_corte", *key},
        ),
        "stability": (stability, {"desv_rel_max", *key}),
    }
    for name, (frame, columns) in needs.items():
        missing = columns - set(frame.columns)
        if missing:
            raise ValueError(f"Tabla {name}: faltan columnas {sorted(missing)}")
    out = _rename(
        pd.DataFrame(adhoc[["fire_id", *key, "umbral", "estado"]]),
        {"umbral": "corte_adhoc", "estado": "estado_adhoc"},
    )
    out = out.merge(
        _rename(
            pd.DataFrame(
                regional[[*key, "mediana", "q1", "q3", "iqr", "cv", "estado_corte"]]
            ),
            {
                "mediana": "corte_regional",
                "q1": "regional_q1",
                "q3": "regional_q3",
                "iqr": "regional_iqr",
                "cv": "regional_cv",
                "estado_corte": "estado_regional",
            },
        ),
        on=key,
        how="left",
    )
    out = out.merge(
        _rename(
            pd.DataFrame(stability[[*key, "desv_rel_max"]]),
            {"desv_rel_max": "regional_loo_desv_rel_max"},
        ),
        on=key,
        how="left",
    )
    cuts = out["indice"].map(
        lambda i: international.get(i) if i in international else None
    )
    out["corte_internacional"] = [
        float(c[int(k) - 1]) if c is not None else np.nan
        for c, k in zip(cuts, out["corte_k"], strict=True)
    ]
    out["dif_regional_internacional"] = (
        out["corte_regional"] - out["corte_internacional"]
    )
    out["dif_adhoc_internacional"] = out["corte_adhoc"] - out["corte_internacional"]
    out["dif_adhoc_regional"] = out["corte_adhoc"] - out["corte_regional"]
    with np.errstate(divide="ignore", invalid="ignore"):
        out["dif_adhoc_regional_en_iqr"] = (
            out["dif_adhoc_regional"] / out["regional_iqr"]
        )
    for label, column in (
        ("internacional", "corte_internacional"),
        ("adhoc", "corte_adhoc"),
    ):
        value = out[column].to_numpy(dtype=float)
        low = out["regional_q1"].to_numpy(dtype=float)
        high = out["regional_q3"].to_numpy(dtype=float)
        known = np.isfinite(value) & np.isfinite(low) & np.isfinite(high)
        inside = (value >= low) & (value <= high)
        flags = [bool(i) if k else None for i, k in zip(inside, known, strict=True)]
        out[f"dentro_iqr_{label}"] = pd.array(flags, dtype="boolean")
    return out.sort_values(["indice", "estrato", "metodo", "fire_id", "corte_k"])
