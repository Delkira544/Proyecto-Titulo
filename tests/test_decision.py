"""Pruebas de las reglas de decisión (ADR-0016), con resultados conocidos."""

import numpy as np
import pytest
from scipy.stats import norm

from burnsev.decision import (
    BORDERLINE,
    DEMONSTRATED,
    EQUIVALENCE,
    NOT_DEMONSTRATED,
    SUPERIORITY,
    boundary_scenarios,
    calibrate_thresholds,
    holm_decide,
    holm_levels,
    p_value,
)


def test_p_values_hand_values():
    assert p_value(SUPERIORITY, 0.0196, 0.01, 0.05) == pytest.approx(norm.sf(1.96))
    # con d = 0, las dos pruebas son iguales: sf(0,05 / 0,02) = sf(2,5)
    assert p_value(EQUIVALENCE, 0.0, 0.02, 0.05) == pytest.approx(norm.sf(2.5))
    # con d = 0,03 domina el lado superior: sf((0,05 - 0,03) / 0,02) = sf(1)
    assert p_value(EQUIVALENCE, 0.03, 0.02, 0.05) == pytest.approx(norm.sf(1.0))
    assert p_value(EQUIVALENCE, -0.03, 0.02, 0.05) == pytest.approx(norm.sf(1.0))
    assert np.isnan(p_value(SUPERIORITY, 0.1, 0.0, 0.05))


def test_holm_levels_and_step_down():
    assert holm_levels(0.025, 4) == pytest.approx([0.00625, 0.025 / 3, 0.0125, 0.025])
    # ordenados: 0,001 pasa (<=0,00625); 0,008 pasa (<=0,00833); 0,02 no
    # (>0,0125) y detiene: 0,022 no se evalúa aunque sea <= 0,025
    out = holm_decide([0.02, 0.001, 0.022, 0.008], 0.025)
    assert [r["decision"] for r in out] == [
        NOT_DEMONSTRATED,
        DEMONSTRATED,
        NOT_DEMONSTRATED,
        DEMONSTRATED,
    ]
    assert [r["paso"] for r in out] == [3, 1, 4, 2]
    # ajustados: 4*0,001; max(.., 3*0,008); max(.., 2*0,02); max(.., 0,022)
    assert [r["p_ajustado"] for r in out] == pytest.approx([0.04, 0.004, 0.04, 0.024])


def test_holm_borderline_uses_calibrated_threshold():
    strict = [[0.004] * 4, [0.004] * 4]
    out = holm_decide([0.001, 0.010], 0.025, strict)
    # m = 2: niveles 0,0125 y 0,025; la segunda pasa el nominal, no el calibrado
    assert [r["decision"] for r in out] == [DEMONSTRATED, BORDERLINE]
    # si la primera queda en el límite, las siguientes tampoco pueden ser firmes
    out = holm_decide([0.006, 0.010], 0.025, [[0.004] * 4, [0.02] * 4])
    assert [r["decision"] for r in out] == [BORDERLINE, BORDERLINE]


def test_holm_not_evaluable_counts_and_blocks():
    out = holm_decide([float("nan"), 0.001], 0.025)
    assert out[1]["decision"] == DEMONSTRATED
    assert out[0]["decision"] == NOT_DEMONSTRATED
    assert np.isnan(out[0]["p_ajustado"])


@pytest.mark.parametrize("target", [0.0, 0.05])
def test_boundary_scenarios_are_feasible(target):
    w = np.array([0.5, 0.3, 0.2])
    psi = np.array([0.10, 0.20, 0.30])
    r = boundary_scenarios(w, psi, target)
    assert len(r) > 1
    assert (np.abs(r) <= psi + 1e-9).all()
    assert r @ w == pytest.approx(np.full(len(r), target), abs=1e-9)
    with pytest.raises(ValueError):
        boundary_scenarios(w, psi, 0.5)


def test_calibrated_threshold_never_more_lenient_and_controls_error():
    w, psi = np.array([0.6, 0.4]), np.array([0.07, 0.07])
    n, big = np.array([400, 300]), np.array([100_000, 80_000])
    rows = calibrate_thresholds(
        EQUIVALENCE,
        w,
        psi,
        n,
        big,
        [0.025],
        delta=0.05,
        reps_screen=20_000,
        reps_refine=100_000,
        keep=3,
        seed=7,
    )
    row = rows[0]
    assert 0 < row["umbral_calibrado"] <= 0.025
    # con pocos discordantes la aproximación normal rechaza de más
    assert row["error_real"] > 0.025
    assert row["umbral_calibrado"] < 0.025
