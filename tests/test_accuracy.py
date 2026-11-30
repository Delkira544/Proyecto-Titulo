"""Pruebas de los estimadores de exactitud, con resultados conocidos.

El ejemplo es el de Stehman (2014, tabla 2). El artículo calcula sin corrección
de población finita; aquí se usa una población 10^6 veces mayor con las mismas
proporciones para que la corrección sea despreciable.
"""

import numpy as np
import pytest

from burnsev.accuracy import stratified_mean, stratified_ratio

# (mapa, referencia) por estrato, tabla 2 de Stehman (2014)
STEHMAN = {
    1: "AA AA AA AA AA AC AB BA BB BC",
    2: "AA BB BB BB BB BB BA BA BB BB",
    3: "BC BC CC CC CC CD CD CB BB BA",
    4: "DD DD DD DD DD DD DD DC DC DB",
}
SIZES = {1: 4e10, 2: 3e10, 3: 2e10, 4: 1e10}
PAIRS = [(h, p[0], p[1]) for h, row in STEHMAN.items() for p in row.split()]
STRATUM = np.array([h for h, _, _ in PAIRS])
MAP = np.array([m for _, m, _ in PAIRS])
REF = np.array([r for _, _, r in PAIRS])


def test_stehman_area_and_overall_accuracy():
    for y, value, se in (
        (REF == "A", 0.35, 0.082),
        (REF == "C", 0.20, 0.064),
        (MAP == REF, 0.63, 0.085),
    ):
        got = stratified_mean(y, STRATUM, SIZES)
        assert got[0] == pytest.approx(value, abs=5e-4)
        assert got[1] == pytest.approx(se, abs=5e-4)


def test_stehman_users_and_producers_accuracy():
    correct_b = (MAP == "B") & (REF == "B")
    users = stratified_ratio(correct_b, MAP == "B", STRATUM, SIZES)
    assert users == pytest.approx((0.574, 0.125), abs=5e-4)
    producers = stratified_ratio(correct_b, REF == "B", STRATUM, SIZES)
    assert producers[0] == pytest.approx(0.794, abs=5e-4)
    # el artículo imprime 0,114: omite el término del estrato 4, cuya varianza de
    # x es 0,100 según su propia tabla 3; con él resulta 0,117 (ADR-0016)
    assert producers[1] == pytest.approx(0.1165, abs=5e-4)


def test_finite_population_correction_and_census():
    y = np.array([1, 0, 1, 1])
    est, se = stratified_mean(y, np.zeros(4), {0: 4})
    assert est == 0.75 and se == 0  # censo: sin error de muestreo
    _, se_half = stratified_mean(y, np.zeros(4), {0: 8})
    assert se_half == pytest.approx(np.sqrt(0.5 * y.var(ddof=1) / 4))


def test_ratio_undefined_when_class_absent_and_errors():
    out = stratified_ratio(np.zeros(4), np.zeros(4), np.zeros(4), {0: 10})
    assert np.isnan(out[0]) and np.isnan(out[1])
    with pytest.raises(ValueError):
        stratified_mean([1], [0], {0: 10})
    with pytest.raises(ValueError):
        stratified_mean([1, 0, 1, 0], [0, 0, 1, 1], {0: 10})


def test_paired_difference_is_unbiased_with_matching_variance():
    """Población sintética conocida: y = acierto_A - acierto_B en -1, 0, 1."""
    rng = np.random.default_rng(20260101)
    sizes = {0: 3000, 1: 1500, 2: 500}
    probs = {0: [0.05, 0.85, 0.10], 1: [0.20, 0.70, 0.10], 2: [0.02, 0.68, 0.30]}
    population = {
        h: rng.choice([-1.0, 0.0, 1.0], size=big, p=probs[h])
        for h, big in sizes.items()
    }
    truth = sum(v.sum() for v in population.values()) / sum(sizes.values())
    take = {0: 150, 1: 100, 2: 200}  # fracciones muy distintas (2 sobrerrepresentado)
    stratum = np.concatenate([np.full(take[h], h) for h in sizes])
    estimates, variances = [], []
    for _ in range(4000):
        y = np.concatenate(
            [rng.choice(population[h], size=take[h], replace=False) for h in sizes]
        )
        est, se = stratified_mean(y, stratum, sizes)
        estimates.append(est)
        variances.append(se**2)
    assert np.mean(estimates) == pytest.approx(truth, abs=0.001)
    assert np.mean(variances) == pytest.approx(np.var(estimates), rel=0.07)
    # sin ponderar, el valor esperado de la media muestral es otro (determinista)
    naive_expected = sum(take[h] * population[h].mean() for h in sizes) / sum(
        take.values()
    )
    assert abs(naive_expected - truth) > 0.01
