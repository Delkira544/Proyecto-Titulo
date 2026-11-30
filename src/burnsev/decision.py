"""Umbrales de decisión y corrección de Holm (ADR-0016).

Holm: procedimiento escalonado descrito por la FDA (2022, *Multiple Endpoints in
Clinical Trials*, «The Holm Procedure»).

La prueba decisoria usa una aproximación normal que puede rechazar de más. Antes
de evaluar se calibra, **solo con los mapas**, el umbral nominal que mantiene el
error en su nivel en el peor reparto de la diferencia entre estratos. Un
resultado que pasa el umbral nominal pero no el calibrado queda «en el límite»
(criterio propio). Ninguna función de este módulo lee la referencia.
"""

import itertools
from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray
from scipy.stats import norm

SUPERIORITY, EQUIVALENCE = "superioridad", "equivalencia"
DEMONSTRATED, BORDERLINE = "demostrada", "en_el_limite"
NOT_DEMONSTRATED = "no_demostrada"


def p_value(kind: str, diff: float, se: float, delta: float) -> float:
    """Valor p unilateral de superioridad o de equivalencia (dos pruebas).

    Superioridad: H0 d <= 0. Equivalencia: máximo de las dos pruebas unilaterales
    (Walker y Nowacki, 2011). Con ``se`` = 0 no hay aproximación: devuelve NaN.
    """
    if se <= 0:
        return float("nan")
    if kind == SUPERIORITY:
        return float(norm.sf(diff / se))
    if kind == EQUIVALENCE:
        return float(max(norm.sf((diff + delta) / se), norm.sf((delta - diff) / se)))
    raise ValueError(f"Tipo de hipótesis desconocido: {kind}")


def boundary_scenarios(
    weights: NDArray, disagreement: NDArray, target: float, tol: float = 1e-12
) -> NDArray[np.float64]:
    """Repartos extremos de la diferencia por estrato en el borde de H0.

    Cada fila es r_h con |r_h| <= psi_h y suma(W_h r_h) = ``target``. Son los
    vértices del conjunto factible (todos los estratos en +-psi_h salvo uno), más
    el reparto proporcional a psi_h.

    Raises:
        ValueError: si ningún reparto alcanza ``target``.
    """
    w, psi = np.asarray(weights, float), np.asarray(disagreement, float)
    reach = float((w * psi).sum())
    if abs(target) > reach + tol:
        raise ValueError(f"target={target} supera la discrepancia ponderada {reach}")
    rows = [psi * (target / reach) if reach > 0 else np.zeros_like(psi)]
    size = psi.size
    for free in range(size):
        others = [i for i in range(size) if i != free]
        for signs in itertools.product((-1.0, 1.0), repeat=size - 1):
            r = np.zeros(size)
            r[others] = np.array(signs) * psi[others]
            r[free] = (target - float((w[others] * r[others]).sum())) / w[free]
            if abs(r[free]) <= psi[free] + tol:
                r[free] = np.clip(r[free], -psi[free], psi[free])
                rows.append(r)
    return np.unique(np.round(np.array(rows), 12), axis=0)


def null_p_values(
    kind: str,
    weights: NDArray,
    disagreement: NDArray,
    real_diff: NDArray,
    n: NDArray,
    population: NDArray,
    *,
    delta: float,
    reps: int,
    seed: int,
) -> NDArray[np.float64]:
    """Valores p simulados cuando la verdad está en el borde de H0.

    En cada estrato se simulan los pares discordantes (multinomial) y se calcula
    el estadístico con el mismo error estándar que la evaluación (con corrección
    de población finita). Para equivalencia el borde es d = +delta y se usa la
    prueba de ese lado, que es la que decide allí.
    """
    rng = np.random.default_rng(seed)
    estimate, variance = np.zeros(reps), np.zeros(reps)
    for w, psi, r, nh, big in zip(
        weights, disagreement, real_diff, n, population, strict=True
    ):
        probs = np.clip([(psi + r) / 2, (psi - r) / 2, 1 - psi], 0, 1)
        counts = rng.multinomial(int(nh), probs / probs.sum(), size=reps)
        mean = (counts[:, 0] - counts[:, 1]) / nh
        s2 = ((counts[:, 0] + counts[:, 1]) / nh - mean**2) * nh / (nh - 1)
        estimate += w * mean
        variance += w**2 * (1 - nh / big) * s2 / nh
    se = np.sqrt(np.maximum(variance, 0))
    with np.errstate(divide="ignore", invalid="ignore"):
        numerator = estimate if kind == SUPERIORITY else delta - estimate
        p = norm.sf(numerator / se)
    return np.where(se > 0, p, 1.0)


def calibrate_thresholds(
    kind: str,
    weights: NDArray,
    disagreement: NDArray,
    n: NDArray,
    population: NDArray,
    levels: Sequence[float],
    *,
    delta: float,
    reps_screen: int,
    reps_refine: int,
    keep: int,
    seed: int,
) -> list[dict]:
    """Umbral nominal calibrado para cada nivel en el peor reparto.

    Para cada nivel a, el umbral calibrado es el menor, entre los repartos, del
    cuantil a de los valores p simulados (nunca mayor que a). Primero se criban
    todos los repartos y los ``keep`` peores de cada nivel se repiten con más
    réplicas.

    Returns:
        Una fila por nivel: ``nivel``, ``umbral_calibrado``, ``error_real`` (tasa
        de falsos positivos del umbral nominal en el peor reparto) y
        ``repartos``.
    """
    target = 0.0 if kind == SUPERIORITY else delta
    scenarios = boundary_scenarios(weights, disagreement, target)

    def simulate(index: int, reps: int, stage: int) -> NDArray:
        return null_p_values(
            kind,
            weights,
            disagreement,
            scenarios[index],
            n,
            population,
            delta=delta,
            reps=reps,
            seed=seed + 10_000 * stage + index,
        )

    screen = np.array(
        [
            np.quantile(simulate(i, reps_screen, 1), list(levels))
            for i in range(len(scenarios))
        ]
    )
    worst = sorted(
        {int(i) for k in range(len(levels)) for i in np.argsort(screen[:, k])[:keep]}
    )
    refined = {i: simulate(i, reps_refine, 2) for i in worst}
    out = []
    for level in levels:
        quantiles = [float(np.quantile(p, level)) for p in refined.values()]
        rates = [float((p <= level).mean()) for p in refined.values()]
        out.append(
            {
                "nivel": float(level),
                "umbral_calibrado": min(float(level), min(quantiles)),
                "error_real": max(rates),
                "repartos": len(scenarios),
            }
        )
    return out


def holm_levels(alpha: float, m: int) -> list[float]:
    """Niveles de Holm: alpha/m, alpha/(m-1), ..., alpha (FDA, 2022)."""
    return [alpha / (m - k) for k in range(m)]


def holm_decide(
    p_values: Sequence[float],
    alpha: float,
    calibrated: Sequence[Sequence[float]] | None = None,
) -> list[dict]:
    """Decisión de Holm, con la marca «en el límite» si hay umbrales calibrados.

    Args:
        p_values: un valor p unilateral por hipótesis (NaN = no evaluable; cuenta
            en m y no puede demostrarse).
        calibrated: ``calibrated[i][k]``, umbral calibrado de la hipótesis i en el
            paso k de Holm.

    Returns:
        Por hipótesis, en el orden de entrada: ``p``, ``p_ajustado``, ``paso``
        (1..m) y ``decision``. Se detiene en el primer paso que no pasa.
    """
    m = len(p_values)
    values = np.asarray(p_values, float)
    order = np.argsort(np.where(np.isnan(values), np.inf, values), kind="stable")
    levels = holm_levels(alpha, m)
    result: list[dict] = [{} for _ in range(m)]
    running, nominal_open, strict_open = 0.0, True, True
    for step, i in enumerate(order.tolist()):
        p = float(values[i])
        if np.isnan(p):
            running = 1.0
            nominal_open = strict_open = False
        else:
            running = max(running, min(1.0, (m - step) * p))
            nominal_open = nominal_open and p <= levels[step]
            limit = levels[step] if calibrated is None else calibrated[i][step]
            strict_open = strict_open and nominal_open and p <= limit
        if strict_open and nominal_open:
            decision = DEMONSTRATED
        elif nominal_open:
            decision = BORDERLINE
        else:
            decision = NOT_DEMONSTRATED
        result[i] = {
            "p": p,
            "p_ajustado": float("nan") if np.isnan(p) else running,
            "paso": step + 1,
            "decision": decision,
        }
    return result
