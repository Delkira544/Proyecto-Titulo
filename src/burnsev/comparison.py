"""Comparación entre estrategias (HU-04.3), según el ADR-0016.

La decisión usa la diferencia de exactitud ponderada por el diseño; McNemar se
calcula solo como información.
"""

from collections.abc import Mapping

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.stats import norm

from burnsev.accuracy import stratified_ratio

BURNED_FROM = 2  # clases 2 a 4 = quemado (ADR-0014)


def correct_points(mapped: ArrayLike, reference: ArrayLike) -> NDArray[np.bool_]:
    """Acierto binario de un mapa (1 sin quemar, 2-4 quemado) por punto."""
    return (np.asarray(mapped) >= BURNED_FROM) == (np.asarray(reference) == 1)


def paired_difference(
    map_a: ArrayLike,
    map_b: ArrayLike,
    reference: ArrayLike,
    domain: ArrayLike,
    stratum: ArrayLike,
    sizes: Mapping,
) -> dict:
    """Diferencia de exactitud global A - B ponderada por el diseño.

    Es la razón estratificada de y = acierto_A - acierto_B sobre los puntos del
    dominio en que **los dos** mapas tienen clase (Stehman, 2014, ec. 27-29). Si
    el dominio es todo el diseño, equivale a la media estratificada (ec. 3 y 25).

    Returns:
        ``diferencia``, ``ee``, ``puntos`` y ``cobertura`` (proporción de área
        del dominio en que ambos mapas tienen clase).
    """
    a, b = np.asarray(map_a), np.asarray(map_b)
    dom, strat = np.asarray(domain, bool), np.asarray(stratum)
    both = dom & (a > 0) & (b > 0)
    y = correct_points(a, reference).astype(float) - correct_points(
        b, reference
    ).astype(float)
    diff, se = stratified_ratio(y * both, both, strat, sizes)
    cover, _ = stratified_ratio(both, dom, strat, sizes)
    return {
        "diferencia": diff,
        "ee": se,
        "puntos": int(both.sum()),
        "cobertura": cover,
    }


def mcnemar(correct_a: ArrayLike, correct_b: ArrayLike) -> dict:
    """McNemar sin ponderar y sin corrección de continuidad (Foody, 2004, ec. 5).

    Solo informativo: supone muestreo aleatorio simple.

    Returns:
        ``b`` (solo acierta A), ``c`` (solo acierta B), ``z`` y ``p_bilateral``
        (NaN si b + c = 0).
    """
    a, other = np.asarray(correct_a, bool), np.asarray(correct_b, bool)
    only_a, only_b = int((a & ~other).sum()), int((other & ~a).sum())
    if only_a + only_b == 0:
        z = p = float("nan")
    else:
        z = (only_a - only_b) / np.sqrt(only_a + only_b)
        p = float(2 * norm.sf(abs(z)))
    return {"b": only_a, "c": only_b, "z": float(z), "p_bilateral": p}


def interval(diff: float, se: float, z: float) -> tuple[float, float]:
    """Intervalo normal diff +- z * se."""
    return diff - z * se, diff + z * se
