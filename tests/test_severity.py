"""Pruebas de la clasificación de severidad por cortes (HU-03.2)."""

import numpy as np
import pandas as pd
import pytest

from burnsev.severity import (
    SIN_DATO,
    classify_by_cuts,
    classify_stratified,
    rdnbr_cuts_to_project_scale,
    regional_cuts,
)

KB = [0.10, 0.27, 0.66]


def test_classify_by_cuts_hand_values():
    x = [-0.2, 0.0999, 0.10, 0.269, 0.27, 0.5, 0.66, 1.2]
    expected = [1, 1, 2, 2, 3, 3, 4, 4]
    assert classify_by_cuts(x, KB).tolist() == expected


def test_classify_nan_is_sin_dato_and_dtype():
    out = classify_by_cuts([np.nan, 0.3], KB)
    assert out.dtype == np.uint8
    assert out.tolist() == [SIN_DATO, 3]


@pytest.mark.parametrize("cuts", [[0.3, 0.2, 0.5], [0.1, 0.1], [], [0.1, np.nan]])
def test_invalid_cuts_raise(cuts):
    with pytest.raises(ValueError):
        classify_by_cuts([0.1], cuts)


def test_classify_stratified_missing_stratum_is_sin_dato():
    values = np.array([[0.05, 0.3], [0.7, 0.3]], dtype=np.float32)
    strata = np.array([[1, 1], [2, 3]], dtype=np.uint8)
    out = classify_stratified(values, strata, {1: KB, 2: [0.2, 0.4, 0.6], 3: None})
    assert out.tolist() == [[1, 3], [4, SIN_DATO]]


def test_stratified_shape_mismatch_raises():
    with pytest.raises(ValueError):
        classify_stratified(np.zeros((2, 2)), np.zeros((2, 3)), {1: KB})


def test_rdnbr_scale_conversion():
    out = rdnbr_cuts_to_project_scale([69.0, 640.0])
    assert out == pytest.approx([0.069, 0.640])


def _regional(rows):
    return pd.DataFrame(
        rows,
        columns=[
            "indice",
            "estrato",
            "metodo",
            "corte_k",
            "mediana",
            "estado_corte",
        ],
    )


def test_regional_cuts_ok_even_if_unstable():
    t = _regional(
        [
            ("dnbr", "forestal", "otsu", k, v, "inestable")
            for k, v in [(1, 0.2), (2, 0.4), (3, 0.7)]
        ]
    )
    assert regional_cuts(t, "dnbr", "forestal", "otsu", 3) == ([0.2, 0.4, 0.7], "ok")


def test_regional_cuts_rejections():
    ins = _regional(
        [("dnbr", "urbano", "otsu", k, np.nan, "insuficiente") for k in (1, 2, 3)]
    )
    assert regional_cuts(ins, "dnbr", "urbano", "otsu", 3) == (None, "insuficiente")
    assert regional_cuts(ins, "bai", "urbano", "otsu", 3) == (
        None,
        "sin_umbral_regional",
    )
    broken = _regional(
        [("dnbr", "f", "o", k, v, "estable") for k, v in [(1, 0.5), (2, 0.4), (3, 0.7)]]
    )
    assert regional_cuts(broken, "dnbr", "f", "o", 3) == (None, "orden_roto")
    short = _regional([("dnbr", "f", "o", 1, 0.1, "estable")])
    assert regional_cuts(short, "dnbr", "f", "o", 3) == (None, "cortes_incompletos")
    nan = _regional(
        [
            ("dnbr", "f", "o", k, v, "estable")
            for k, v in [(1, 0.1), (2, np.nan), (3, 0.7)]
        ]
    )
    assert regional_cuts(nan, "dnbr", "f", "o", 3) == (None, "no_finito")


def test_adhoc_cuts_states():
    from burnsev.severity import adhoc_cuts

    rows = [
        ("e1", "f", "dnbr", "kde_minimo", k, v, "ok")
        for k, v in [(1, 0.1), (2, 0.3), (3, 0.6)]
    ]
    cols = ["fire_id", "estrato", "indice", "metodo", "corte_k", "umbral", "estado"]
    t = pd.DataFrame(rows, columns=cols)
    assert adhoc_cuts(t, "e1", "dnbr", "f", "kde_minimo", 3)[0] == [0.1, 0.3, 0.6]
    t.loc[1, "estado"] = "no_alcanzado"
    assert adhoc_cuts(t, "e1", "dnbr", "f", "kde_minimo", 3) == (None, "no_alcanzado")
    assert adhoc_cuts(t, "e2", "dnbr", "f", "kde_minimo", 3) == (
        None,
        "sin_umbral_adhoc",
    )


def test_adhoc_tasks_reproducible_and_min_pixels():
    from burnsev.severity import build_adhoc_tasks

    rng = np.random.default_rng(0)
    px = pd.DataFrame(
        {
            "fire_id": ["e1"] * 50 + ["e1"] * 5,
            "estrato": ["forestal"] * 50 + ["otras"] * 5,
            "zona": ["dentro"] * 55,
            "dnbr": rng.normal(size=55),
        }
    )
    kw = {"n_classes": 4}
    a, skip = build_adhoc_tasks(
        px, ["dnbr"], zone="dentro", min_pixels=10, base_seed=1, kwargs=kw
    )
    b, _ = build_adhoc_tasks(
        px, ["dnbr"], zone="dentro", min_pixels=10, base_seed=1, kwargs=kw
    )
    assert len(a) == 1 and len(skip) == 1 and skip[0]["estrato"] == "otras"
    assert a[0]["kwargs"]["seed"] == b[0]["kwargs"]["seed"]
