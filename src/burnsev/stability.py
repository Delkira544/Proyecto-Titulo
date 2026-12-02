"""Estabilidad de los umbrales regionales ante la semilla y los datos (ADR-0030).

Funciones puras sobre tablas largas de umbrales por incendio. El cálculo de los
umbrales por incendio es el de la etapa 07 (``burnsev.thresholds``); aquí solo se
agrega y se mide cuánto se mueve el umbral regional entre repeticiones.

Cambio relativo de un corte = (máximo - mínimo) / |mediana| del umbral regional
entre repeticiones (definición del ADR-0027).
"""

from collections.abc import Sequence
from typing import Final

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike, NDArray

from burnsev.thresholds import ESTADO_OK

UNIT: Final = ["estrato", "indice", "metodo", "corte_k"]


def subsample_fraction(
    values: ArrayLike, fraction: float, seed: int
) -> NDArray[np.float64]:
    """Conserva al azar ``fraction`` de los valores, sin reemplazo.

    Es determinista para una misma semilla. Se conserva el orden original.

    Raises:
        ValueError: si ``fraction`` no está en (0, 1) o no queda ningún valor.
    """
    if not 0 < fraction < 1:
        raise ValueError(f"La fracción debe estar entre 0 y 1: {fraction}")
    x = np.asarray(values, dtype=np.float64)
    size = int(round(x.size * fraction))
    if size < 1:
        raise ValueError("La submuestra quedaría vacía")
    keep = np.sort(np.random.default_rng(seed).choice(x.size, size, replace=False))
    return x[keep]


def regional_median(thresholds: pd.DataFrame) -> pd.DataFrame:
    """Mediana entre incendios del umbral por unidad (estrato, índice, método, corte).

    Solo cuentan las filas con estado ``ok`` y umbral finito. No se exige un mínimo
    de incendios; ``n_incendios`` informa cuántos aportan.

    Raises:
        ValueError: si faltan columnas.
    """
    missing = {*UNIT, "umbral", "estado"} - set(thresholds.columns)
    if missing:
        raise ValueError(f"Faltan columnas: {sorted(missing)}")
    valid = thresholds[
        (thresholds["estado"] == ESTADO_OK) & np.isfinite(thresholds["umbral"])
    ]
    grouped = valid.groupby(UNIT, observed=True)["umbral"]
    out = pd.DataFrame(
        {"mediana": grouped.median(), "n_incendios": grouped.size()}
    ).reset_index()
    return out


def relative_change(regional: Sequence[pd.DataFrame]) -> pd.DataFrame:
    """Cambio relativo de cada unidad entre repeticiones.

    Args:
        regional: una tabla de ``regional_median`` por repetición.

    Returns:
        Una fila por unidad con ``repeticiones`` (con valor), ``minimo``,
        ``mediana``, ``maximo``, ``cambio_relativo`` y ``n_incendios_min``. El
        cambio es NaN si la mediana es 0 o hay menos de 2 repeticiones con valor.

    Raises:
        ValueError: si no hay repeticiones.
    """
    if not regional:
        raise ValueError("Se necesita al menos una repetición")
    stacked = pd.concat(
        [t.assign(repeticion=i) for i, t in enumerate(regional)], ignore_index=True
    )
    grouped = stacked.groupby(UNIT, observed=True)
    out = pd.DataFrame(
        {
            "repeticiones": grouped["mediana"].count(),
            "minimo": grouped["mediana"].min(),
            "mediana": grouped["mediana"].median(),
            "maximo": grouped["mediana"].max(),
            "n_incendios_min": grouped["n_incendios"].min(),
        }
    ).reset_index()
    spread = out["maximo"] - out["minimo"]
    with np.errstate(divide="ignore", invalid="ignore"):
        change = spread / out["mediana"].abs()
    change[(out["mediana"] == 0) | (out["repeticiones"] < 2)] = np.nan
    out["cambio_relativo"] = change
    return out


def summarize_change(
    change: pd.DataFrame, *, limit: float, main_strata: Sequence[str]
) -> pd.DataFrame:
    """Resumen del cambio relativo por método y ámbito.

    Ámbitos: ``principal`` (estratos principales) y ``otros`` (el resto). Un corte
    es sensible si su cambio supera ``limit``; los cortes sin cambio definido no
    entran en la cuenta de cortes ni en los percentiles.

    Returns:
        Por ámbito y método: ``cortes``, ``mediana``, ``p90``, ``maximo`` (del
        cambio relativo) y ``sensibles``.
    """
    if limit <= 0:
        raise ValueError("El límite debe ser positivo")
    frame = change.assign(
        ambito=np.where(change["estrato"].isin(list(main_strata)), "principal", "otros")
    )
    rows = []
    for scope in ("principal", "otros"):
        for method in sorted(frame["metodo"].unique()):
            part = frame[(frame["ambito"] == scope) & (frame["metodo"] == method)]
            if part.empty:
                continue
            values = np.asarray(part["cambio_relativo"], dtype=float)
            values = values[np.isfinite(values)]
            has = values.size > 0
            rows.append(
                {
                    "ambito": scope,
                    "metodo": method,
                    "cortes": int(values.size),
                    "mediana": float(np.median(values)) if has else np.nan,
                    "p90": float(np.quantile(values, 0.9)) if has else np.nan,
                    "maximo": float(values.max()) if has else np.nan,
                    "sensibles": int((values > limit).sum()),
                }
            )
    return pd.DataFrame(rows)
