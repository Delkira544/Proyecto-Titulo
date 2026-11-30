"""Estimadores de exactitud para muestreo estratificado (Stehman, 2014).

Los estratos pueden ser distintos de las clases del mapa: cada punto conserva el
estrato en que se sorteó. ``N`` es el tamaño del estrato en píxeles y los puntos
llegan como arreglos paralelos.

- Media: ec. 3; varianza: ec. 25-26 (con corrección de población finita).
- Razón (usuario, productor, dominios): ec. 27-29.
"""

from collections.abc import Mapping, Sequence

import numpy as np
from numpy.typing import ArrayLike, NDArray

BURNED, UNBURNED = 1, 0
CLASS_NAMES = {BURNED: "quemado", UNBURNED: "no_quemado"}


def _strata(
    values: Sequence[NDArray], stratum: NDArray, sizes: Mapping
) -> list[tuple[float, int, list[NDArray]]]:
    """(N_h, n_h, valores) por estrato; exige al menos 2 puntos en cada uno."""
    out = []
    unknown = set(np.unique(stratum).tolist()) - set(sizes)
    if unknown:
        raise ValueError(f"Puntos en estratos sin tamaño: {unknown}")
    for key, big in sizes.items():
        mask = stratum == key
        n = int(mask.sum())
        if n < 2:
            raise ValueError(f"Estrato {key!r} con {n} puntos (se requieren 2)")
        if n > big:
            raise ValueError(f"Estrato {key!r}: más puntos que píxeles")
        out.append((float(big), n, [v[mask] for v in values]))
    return out


def stratified_mean(
    y: ArrayLike, stratum: ArrayLike, sizes: Mapping
) -> tuple[float, float]:
    """Media poblacional de ``y`` y su error estándar (ec. 3 y 25-26).

    ``y`` puede ser cualquier observación por punto: 0/1 para exactitud o área, o
    acierto_A - acierto_B (-1, 0, 1) para la diferencia entre dos mapas.

    Args:
        sizes: estrato -> número de píxeles N_h. La población es su suma.

    Returns:
        (estimación, error estándar).
    """
    obs = np.asarray(y, dtype=float)
    data = _strata([obs], np.asarray(stratum), sizes)
    total = sum(big for big, _, _ in data)
    estimate = sum(big * v[0].mean() for big, _, v in data) / total
    variance = sum(big**2 * (1 - n / big) * v[0].var(ddof=1) / n for big, n, v in data)
    return float(estimate), float(np.sqrt(variance) / total)


def stratified_ratio(
    y: ArrayLike, x: ArrayLike, stratum: ArrayLike, sizes: Mapping
) -> tuple[float, float]:
    """Razón combinada R = total(y) / total(x) y su error estándar (ec. 27-29).

    Devuelve (NaN, NaN) si el total estimado de ``x`` es 0 (clase ausente en la
    muestra: la exactitud no está definida).
    """
    obs_y, obs_x = np.asarray(y, float), np.asarray(x, float)
    data = _strata([obs_y, obs_x], np.asarray(stratum), sizes)
    total_x = sum(big * v[1].mean() for big, _, v in data)
    if total_x <= 0:
        return float("nan"), float("nan")
    ratio = sum(big * v[0].mean() for big, _, v in data) / total_x
    variance = 0.0
    for big, n, (yh, xh) in data:
        residual = yh - ratio * xh  # var(y - Rx) = s2y + R2 s2x - 2R sxy
        variance += big**2 * (1 - n / big) * residual.var(ddof=1) / n
    return float(ratio), float(np.sqrt(variance) / total_x)
