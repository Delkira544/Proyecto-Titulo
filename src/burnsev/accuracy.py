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

from burnsev.sampling import coverage_fraction, reference_border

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


def label_reference(
    geometry,
    transform,
    shape: tuple[int, int],
    rows: NDArray,
    cols: NDArray,
    zone: NDArray,
    *,
    sub: int,
    majority: float,
    widths: Sequence[int],
) -> dict[str, NDArray]:
    """Etiqueta de referencia de los puntos y su condición de borde.

    Un píxel es «quemado» si la referencia cubre más de ``majority`` de su
    superficie (ADR-0014). ``borde_{a}`` indica si es borde de clase con ancho a.

    Returns:
        ``referencia`` (1 quemado, 0 no quemado) y ``borde_{a}`` por cada ancho.
    """
    burned = coverage_fraction(geometry, transform, shape, sub) > majority
    out: dict[str, NDArray] = {"referencia": burned[rows, cols].astype(np.uint8)}
    for width in widths:
        out[f"borde_{width}"] = reference_border(burned, zone, width)[rows, cols]
    return out


def cohen_kappa(matrix: ArrayLike) -> float:
    """Kappa de una matriz de proporciones de área (métrica secundaria, ADR-0015).

    NaN si el acuerdo esperado es 1 (una sola clase en mapa y referencia).
    """
    p = np.asarray(matrix, float)
    p = p / p.sum()
    observed = float(np.trace(p))
    expected = float((p.sum(axis=1) * p.sum(axis=0)).sum())
    if np.isclose(expected, 1.0):
        return float("nan")
    return (observed - expected) / (1 - expected)


def evaluate_map(
    mapped: ArrayLike,
    reference: ArrayLike,
    domain: ArrayLike,
    stratum: ArrayLike,
    sizes: Mapping,
    *,
    z: float,
) -> tuple[list[dict], list[dict]]:
    """Matriz de confusión y exactitudes de un mapa quemado / no quemado.

    Todas las cifras son razones estratificadas sobre los puntos del dominio en
    que el mapa tiene clase, así el mismo cálculo sirve para el diseño completo,
    para un dominio (p. ej. sin bordes de 2 píxeles) y para mapas con huecos.

    Args:
        mapped: clase del mapa por punto: 1 sin quemar, 2-4 quemado, 0 sin dato.
        reference: 1 quemado, 0 no quemado.
        domain: puntos que pertenecen al dominio evaluado.
        sizes: estrato -> N_h.
        z: cuantil normal del intervalo (1,96 para 95 %).

    Returns:
        (métricas, celdas de la matriz). Cada métrica trae ``valor``, ``ee``,
        ``ic_inf`` e ``ic_sup`` (recortados a [0, 1]) y ``n`` (puntos del
        denominador). Cada celda trae su proporción de área y conteo muestral.
    """
    mapped, ref = np.asarray(mapped), np.asarray(reference)
    dom, strat = np.asarray(domain, bool), np.asarray(stratum)
    valid = dom & (mapped > 0)
    map_class = np.where(mapped >= 2, BURNED, UNBURNED)

    def metric(name: str, cls: str, numerator: NDArray, denominator: NDArray):
        value, se = stratified_ratio(numerator, denominator, strat, sizes)
        low, high = value - z * se, value + z * se
        return {
            "metrica": name,
            "clase": cls,
            "valor": value,
            "ee": se,
            "ic_inf": max(0.0, low) if np.isfinite(low) else low,
            "ic_sup": min(1.0, high) if np.isfinite(high) else high,
            "n": int(denominator.sum()),
        }

    correct = valid & (map_class == ref)
    metrics = [
        metric("exactitud_global", "ambas", correct, valid),
        metric("cobertura_mapa", "ambas", valid, dom),
    ]
    for cls, name in CLASS_NAMES.items():
        hit = correct & (ref == cls)
        metrics.append(
            metric("exactitud_usuario", name, hit, valid & (map_class == cls))
        )
        metrics.append(metric("exactitud_productor", name, hit, valid & (ref == cls)))
    cells = []
    matrix = np.zeros((2, 2))
    for i, map_name in CLASS_NAMES.items():
        for j, ref_name in CLASS_NAMES.items():
            cell = valid & (map_class == i) & (ref == j)
            value, se = stratified_ratio(cell, valid, strat, sizes)
            matrix[i, j] = value
            cells.append(
                {
                    "mapa": map_name,
                    "referencia": ref_name,
                    "proporcion_area": value,
                    "ee": se,
                    "puntos": int(cell.sum()),
                }
            )
    kappa = cohen_kappa(matrix) if np.isfinite(matrix).all() else float("nan")
    metrics.append(
        {"metrica": "kappa", "clase": "ambas", "valor": kappa, "n": int(valid.sum())}
    )
    return metrics, cells
