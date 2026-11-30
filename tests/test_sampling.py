"""Pruebas del diseño y sorteo de la muestra de validación (ADR-0028).

Datos sintéticos pequeños con resultados calculados a mano.
"""

import numpy as np
import pandas as pd
import pytest
from rasterio.transform import Affine
from shapely.geometry import MultiPolygon, box

from burnsev.sampling import (
    allocate_with_minimum,
    class_minimum_met,
    common_frame,
    coverage_fraction,
    draw_stratum,
    edge_allocation,
    group_minimum,
    paired_standard_error,
    plan_interior_allocation,
    reference_border,
    sampling_domain,
    simulate_equivalence_power,
    standard_error_target,
)

GRID = Affine(20, 0, 0, 0, -20, 40)  # píxeles de 20 m, origen arriba a la izquierda


def test_coverage_fraction_hand_values_and_majority():
    # cubre el primer píxel y 6 m de 20 (30 %) del segundo, en las dos filas
    f = coverage_fraction(box(0, 0, 26, 40), GRID, (2, 3), sub=10)
    assert f == pytest.approx(np.array([[1, 0.3, 0], [1, 0.3, 0]]))
    assert (f > 0.5).tolist() == [[True, False, False], [True, False, False]]


def test_coverage_fraction_multipolygon_across_blocks():
    shape = (600, 2)  # más filas que un bloque
    transform = Affine(20, 0, 0, 0, -20, 12000)
    geom = MultiPolygon([box(0, 11980, 20, 12000), box(20, 0, 40, 20)])
    f = coverage_fraction(geom, transform, shape, sub=4)
    assert f[0, 0] == 1 and f[599, 1] == 1 and f.sum() == 2


def test_reference_border_width_one_and_two():
    zone = np.ones((3, 8), bool)
    burned = np.zeros((3, 8), bool)
    burned[:, 4:] = True
    assert reference_border(burned, zone, 0).sum() == 0
    one = reference_border(burned, zone, 1)
    assert one[1].tolist() == [False] * 3 + [True, True] + [False] * 3
    two = reference_border(burned, zone, 2)
    assert two[1].tolist() == [False] * 2 + [True] * 4 + [False] * 2


def test_zone_limit_is_not_a_class_border():
    zone = np.ones((4, 6), bool)
    zone[:, 3:] = False
    burned = zone.copy()  # todo lo de la zona está quemado
    assert not reference_border(burned, zone, 2).any()


def test_common_frame_requires_class_in_every_map():
    maps = {"a": np.array([1, 2, 0, 1, 1]), "b": np.array([1, 0, 3, 4, 2])}
    zone = np.array([True, True, True, True, False])
    strata = np.array([1, 1, 1, 0, 1])
    frame = common_frame(maps, zone, strata, [1, 3])
    assert frame.tolist() == [True, False, False, False, False]
    domain = sampling_domain(np.array([True, True, False]), np.array([0, 1, 1], bool))
    assert domain.tolist() == [1, 2, 0]


def test_allocate_proportional_with_minimum():
    assert allocate_with_minimum([600, 300, 100], 100, 5).tolist() == [60, 30, 10]
    # el estrato chico sube al mínimo 20 y el resto se reparte 600:300
    out = allocate_with_minimum([600, 300, 10], 110, 10)
    assert out.sum() == 110 and out.tolist() == [67, 33, 10]
    assert allocate_with_minimum([500, 500], 100, 50).tolist() == [50, 50]
    assert allocate_with_minimum([1000, 5], 100, 10).tolist() == [90, 5]
    with pytest.raises(ValueError):
        allocate_with_minimum([10, 10], 5, 5)


def test_class_minimum_hand_values():
    n = np.array([100])
    # esperados 50; desviación 5; 50 - 3*5 = 35
    half = np.array([[0.5]])
    assert class_minimum_met(n, half, minimum=35, n_sd=3)
    assert not class_minimum_met(n, half, minimum=36, n_sd=3)


def test_group_minimum_is_smallest_total():
    sizes, share = np.array([10_000.0]), np.array([[0.2]])
    total = group_minimum(sizes, share, minimum_class=50, n_sd=3, minimum_stratum=10)
    assert class_minimum_met(np.array([total]), share, 50, 3)
    assert not class_minimum_met(np.array([total - 1]), share, 50, 3)
    with pytest.raises(ValueError):
        group_minimum(
            np.array([60.0]), share, minimum_class=50, n_sd=3, minimum_stratum=10
        )


def test_standard_error_target_and_paired_error():
    # (0,05 - 0) / (2,497705 + 1,281552) y (0,05 - 0,02) / (2,497705 + 0,841621)
    assert standard_error_target(0.05, 0.025 / 4, 0.80) == pytest.approx(
        0.013230, abs=1e-6
    )
    assert standard_error_target(0.05, 0.025 / 4, 0.80, 0.02) == pytest.approx(
        0.008984, abs=1e-6
    )
    # un estrato: sqrt(0,25 / 100) = 0,05
    se = paired_standard_error(np.array([1.0]), np.array([0.25]), np.array([100]))
    assert se == pytest.approx(0.05)


def _strata() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "aoi": ["001", "001", "004", "004"],
            "uso": ["forestal", "otras", "forestal", "otras"],
            "N": [40_000, 20_000, 80_000, 20_000],
            "m1": [0.30, 0.15, 0.40, 0.20],
            "m2": [0.55, 0.40, 0.60, 0.35],
            "par": [0.25, 0.25, 0.20, 0.15],
        }
    )


def _plan(assumed_diff: float):
    return plan_interior_allocation(
        _strata(),
        map_columns=["m1", "m2"],
        pair_columns=["par"],
        minimum_class=50,
        n_sd=3,
        minimum_stratum=50,
        delta=0.05,
        alpha_side=0.025 / 4,
        power=0.80,
        assumed_diff=assumed_diff,
    )


def test_plan_meets_both_criteria():
    table, info = _plan(0.02)
    weights = (table["N"] / table["N"].sum()).to_numpy()
    se = paired_standard_error(
        weights, table["par"].to_numpy(), table["n"].to_numpy(), 0.02
    )
    assert se <= standard_error_target(0.05, 0.025 / 4, 0.80, 0.02)
    for _, group in table.groupby("aoi"):
        assert class_minimum_met(
            group["n"].to_numpy(), group[["m1", "m2"]].to_numpy().T, 50, 3
        )
    assert (table["n"] >= 50).all()
    assert info["factor"] >= 1
    assert table["n"].sum() > _plan(0.0)[0]["n"].sum()


def test_edge_allocation_keeps_sampling_fraction():
    out = edge_allocation(np.array([100, 10]), np.array([1000, 500]), np.array([95, 3]))
    assert out.tolist() == [10, 1]


def test_simulated_power_close_to_target():
    w, psi, n = np.array([1.0]), np.array([0.2]), np.array([842])
    power = simulate_equivalence_power(
        w,
        psi,
        n,
        true_diff=0.0,
        delta=0.05,
        alpha_side=0.025,
        reps=40_000,
        seed=1,
    )
    # n = (1,96 + 1,2816)^2 * 0,2 / 0,05^2 = 840,6
    assert power == pytest.approx(0.80, abs=0.02)


def test_draw_is_reproducible_and_stays_in_stratum():
    mask = np.zeros((50, 40), bool)
    mask[10:30, 5:25] = True
    a = draw_stratum(mask, 30, 20260101, "muestreo", "001", "forestal", "interior")
    b = draw_stratum(mask, 30, 20260101, "muestreo", "001", "forestal", "interior")
    other = draw_stratum(mask, 30, 20260101, "muestreo", "001", "forestal", "borde")
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    assert not (np.array_equal(a[0], other[0]) and np.array_equal(a[1], other[1]))
    assert mask[a].all()
    assert len(set(zip(a[0].tolist(), a[1].tolist(), strict=True))) == 30
    flat = np.ravel_multi_index(a, mask.shape)
    assert (np.diff(flat) > 0).all()  # ordenados y sin repetidos
    with pytest.raises(ValueError):
        draw_stratum(mask, 401, 20260101, "x")
