"""Pruebas de los estimadores de exactitud, con resultados conocidos.

El ejemplo es el de Stehman (2014, tabla 2). El artículo calcula sin corrección
de población finita; aquí se usa una población 10^6 veces mayor con las mismas
proporciones para que la corrección sea despreciable.
"""

import numpy as np
import pytest
from rasterio.transform import Affine
from shapely.geometry import box

from burnsev.accuracy import (
    cohen_kappa,
    evaluate_map,
    label_reference,
    stratified_mean,
    stratified_ratio,
)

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


def _by(metrics):
    return {(m["metrica"], m["clase"]): m for m in metrics}


def test_evaluate_map_census_hand_values():
    """Censo de 10 píxeles: valores de una matriz conocida y error cero."""
    #            4 aciertos q | 2 comisión | 1 omisión | 3 aciertos nq
    mapped = np.array([2, 3, 4, 2, 2, 3, 1, 1, 1, 1])
    ref = np.array([1, 1, 1, 1, 0, 0, 1, 0, 0, 0])
    metrics, cells = evaluate_map(
        mapped, ref, np.ones(10), np.zeros(10), {0: 10}, z=1.96
    )
    m = _by(metrics)
    assert m["exactitud_global", "ambas"]["valor"] == pytest.approx(0.7)
    assert m["exactitud_global", "ambas"]["ee"] == 0
    assert m["exactitud_usuario", "quemado"]["valor"] == pytest.approx(4 / 6)
    assert m["exactitud_productor", "quemado"]["valor"] == pytest.approx(4 / 5)
    assert m["exactitud_usuario", "no_quemado"]["valor"] == pytest.approx(3 / 4)
    assert m["exactitud_productor", "no_quemado"]["valor"] == pytest.approx(3 / 5)
    got = {(c["mapa"], c["referencia"]): c["puntos"] for c in cells}
    assert got == {
        ("quemado", "quemado"): 4,
        ("quemado", "no_quemado"): 2,
        ("no_quemado", "quemado"): 1,
        ("no_quemado", "no_quemado"): 3,
    }
    # po = 0,7; pe = 0,6*0,5 + 0,4*0,5 = 0,5; kappa = 0,4
    assert m["kappa", "ambas"]["valor"] == pytest.approx(0.4)


def test_evaluate_map_weights_strata_not_points():
    # estrato 0 (100 px): 1 de 2 correcto; estrato 1 (300 px): 2 de 2 correctos
    mapped = np.array([2, 2, 1, 1])
    ref = np.array([1, 0, 0, 0])
    strata = np.array([0, 0, 1, 1])
    metrics, _ = evaluate_map(mapped, ref, np.ones(4), strata, {0: 100, 1: 300}, z=1.96)
    m = _by(metrics)
    assert m["exactitud_global", "ambas"]["valor"] == pytest.approx(0.875)


def test_evaluate_map_domain_and_missing_class():
    mapped = np.array([2, 0, 1, 2, 1, 1])
    ref = np.array([1, 1, 0, 0, 0, 1])
    domain = np.array([1, 1, 1, 1, 1, 0], bool)  # el último queda fuera
    metrics, cells = evaluate_map(mapped, ref, domain, np.zeros(6), {0: 6}, z=1.96)
    m = _by(metrics)
    assert m["cobertura_mapa", "ambas"]["valor"] == pytest.approx(4 / 5)
    assert m["exactitud_global", "ambas"]["valor"] == pytest.approx(3 / 4)
    assert sum(c["puntos"] for c in cells) == 4
    assert sum(c["proporcion_area"] for c in cells) == pytest.approx(1)


def test_cohen_kappa_undefined_with_single_class():
    assert np.isnan(cohen_kappa([[1.0, 0.0], [0.0, 0.0]]))


def test_label_reference_majority_and_border():
    transform = Affine(20, 0, 0, 0, -20, 60)
    geom = box(0, 0, 52, 60)  # columnas 0-1 completas; columna 2 al 60 %
    rows, cols = np.array([1, 1, 1, 1]), np.array([0, 2, 3, 5])
    out = label_reference(
        geom,
        transform,
        (3, 6),
        rows,
        cols,
        np.ones((3, 6), bool),
        sub=10,
        majority=0.5,
        widths=[1, 2],
    )
    assert out["referencia"].tolist() == [1, 1, 0, 0]
    assert out["borde_1"].tolist() == [False, True, True, False]
    assert out["borde_2"].tolist() == [False, True, True, False]
