"""Pruebas de la comparación entre estrategias, con resultados calculados a mano."""

import numpy as np
import pytest

from burnsev.comparison import correct_points, interval, mcnemar, paired_difference


def test_correct_points_binary():
    assert correct_points([1, 2, 3, 4, 1], [0, 1, 0, 1, 1]).tolist() == [
        True,
        True,
        False,
        True,
        False,
    ]


def test_paired_difference_weights_strata():
    ref = np.array([1, 1, 1, 1])
    a = np.array([2, 2, 2, 2])  # acierta los cuatro
    b = np.array([1, 2, 2, 2])  # falla el primero (estrato 0)
    strata = np.array([0, 0, 1, 1])
    out = paired_difference(a, b, ref, np.ones(4), strata, {0: 100, 1: 300})
    # estrato 0: media 0,5; estrato 1: 0 -> 100 * 0,5 / 400
    assert out["diferencia"] == pytest.approx(0.125)
    # var = 100^2 (1 - 2/100) var([1, 0]) / 2 = 10000 * 0,98 * 0,5 / 2
    assert out["ee"] == pytest.approx(np.sqrt(10_000 * 0.98 * 0.25) / 400)
    assert out["cobertura"] == 1 and out["puntos"] == 4


def test_paired_difference_uses_only_points_with_both_maps():
    ref = np.array([1, 1, 1, 1])
    a = np.array([2, 0, 2, 2])
    b = np.array([1, 2, 2, 2])
    out = paired_difference(a, b, ref, np.ones(4), np.zeros(4), {0: 4})
    assert out["puntos"] == 3
    assert out["cobertura"] == pytest.approx(0.75)
    assert out["diferencia"] == pytest.approx(1 / 3)


def test_mcnemar_hand_values():
    # Foody (2004), tabla 2B: 10 y 5 discordantes -> z = 5 / sqrt(15)
    a = np.array([1] * 158 + [1] * 10 + [0] * 5 + [0] * 27)
    b = np.array([1] * 158 + [0] * 10 + [1] * 5 + [0] * 27)
    out = mcnemar(a, b)
    assert (out["b"], out["c"]) == (10, 5)
    assert out["z"] == pytest.approx(5 / np.sqrt(15))
    assert out["z"] == pytest.approx(1.29, abs=0.005)  # valor publicado
    assert out["p_bilateral"] > 0.05


def test_mcnemar_without_discordant_pairs():
    out = mcnemar([1, 0], [1, 0])
    assert out["b"] == out["c"] == 0 and np.isnan(out["z"])


def test_interval():
    assert interval(0.1, 0.02, 2.0) == pytest.approx((0.06, 0.14))
