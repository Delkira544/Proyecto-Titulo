"""Pruebas de umbrales Otsu multinivel y mínimos KDE con datos sintéticos."""

from typing import Any

import numpy as np
import pandas as pd
import pytest

from burnsev.thresholds import (
    ESTADO_NO_ALCANZADO,
    ESTADO_OK,
    build_threshold_tasks,
    kde_minima,
    multiotsu_thresholds,
    run_threshold_task,
    search_bandwidth_for_minima,
)


def _unimodal(n=3000, seed=1):
    return np.random.default_rng(seed).normal(size=n)


def _bimodal(n=3000, seed=1):
    rng = np.random.default_rng(seed)
    return np.r_[rng.normal(-3, 1, n // 2), rng.normal(3, 1, n // 2)]


def _trimodal(n=3000, seed=1):
    rng = np.random.default_rng(seed)
    return np.r_[
        rng.normal(-6, 1, n // 3), rng.normal(0, 1, n // 3), rng.normal(6, 1, n // 3)
    ]


def _cuatrimodal(n=4000, seed=1):
    rng = np.random.default_rng(seed)
    return np.r_[
        rng.normal(-9, 1, n // 4),
        rng.normal(-3, 1, n // 4),
        rng.normal(3, 1, n // 4),
        rng.normal(9, 1, n // 4),
    ]


def test_multiotsu_cuts_fall_between_modes():
    cuts = multiotsu_thresholds(_trimodal(), n_classes=3, nbins=256)
    assert cuts.size == 2
    assert cuts[0] == pytest.approx(-3.0, abs=0.5)
    assert cuts[1] == pytest.approx(3.0, abs=0.5)
    cuts4 = multiotsu_thresholds(_cuatrimodal(), n_classes=4, nbins=256)
    assert cuts4.size == 3
    for cut, (lo, hi) in zip(cuts4, [(-9, -3), (-3, 3), (3, 9)], strict=True):
        assert lo < cut < hi
    assert np.all(np.diff(cuts4) > 0)


def test_multiotsu_rejects_degenerate():
    with pytest.raises(ValueError, match="constante"):
        multiotsu_thresholds(np.ones(100), n_classes=4, nbins=256)
    with pytest.raises(ValueError, match="al menos"):
        multiotsu_thresholds([1.0, 2.0], n_classes=4, nbins=256)


def test_kde_minima_bimodal_midpoint():
    x = _bimodal()
    # h fijo razonable para modas en ±3: un único mínimo cerca de 0
    grid, dens, minima = kde_minima(x, 0.5, 512)
    assert grid.size == dens.size == 512
    assert minima.size == 1
    assert minima[0] == pytest.approx(0.0, abs=0.5)


def test_kde_minima_unimodal_has_none():
    _, _, minima = kde_minima(_unimodal(), 0.5, 512)
    assert minima.size == 0


_SEARCH: dict[str, Any] = {
    "factor_range": [0.25, 4.0],
    "n_factors": 33,
    "n_points": 512,
}


def test_search_bandwidth_reaches_target():
    out = search_bandwidth_for_minima(_trimodal(), n_minima=2, **_SEARCH)
    assert out["estado"] == ESTADO_OK
    assert 0.25 <= out["factor"] <= 4.0
    assert out["h"] == pytest.approx(out["factor"] * out["h_silverman"])
    assert out["minima"].size == 2
    assert out["minima"][0] == pytest.approx(-3.0, abs=0.7)
    assert out["minima"][1] == pytest.approx(3.0, abs=0.7)


def test_search_bandwidth_not_reached():
    # Con factores >= 1 (solo suavizar más) una bimodal nunca llega a 3 mínimos.
    # Nota: con factores < 1 el sub-suavizado sí puede fabricar mínimos de ruido,
    # por eso la etapa solo procesa combinaciones ya declaradas multimodales.
    out = search_bandwidth_for_minima(
        _bimodal(), n_minima=3, factor_range=[1.0, 4.0], n_factors=9, n_points=512
    )
    assert out["estado"] == ESTADO_NO_ALCANZADO
    assert np.isnan(out["h"]) and np.isnan(out["factor"])
    assert out["minima"].size == 3 and np.all(np.isnan(out["minima"]))


def test_search_bandwidth_rejects_bad_range():
    with pytest.raises(ValueError, match="Rango"):
        search_bandwidth_for_minima(
            _bimodal(), n_minima=1, factor_range=[2.0, 0.5], n_factors=5, n_points=256
        )


_TASK_KW: dict[str, Any] = {
    "n_classes": 4,
    "nbins": 256,
    "clip_pct": [0.5, 99.5],
    "n_sample": 2000,
    "factor_range": [0.25, 4.0],
    "n_factors": 33,
    "n_points": 512,
    "seed": 7,
}


def _task(values):
    return {
        "key": {"fire_id": "f1", "estrato": "forestal", "indice": "dnbr"},
        "values": values,
        "kwargs": _TASK_KW,
    }


def test_run_threshold_task_schema_and_order():
    rows = run_threshold_task(_task(_cuatrimodal()))
    assert len(rows) == 2 * 3  # 2 métodos × (n_clases − 1) cortes
    by_method = pd.DataFrame(rows).groupby("metodo")
    for _, part in by_method:
        assert list(part["corte_k"]) == [1, 2, 3]
        assert np.all(np.diff(part["umbral"]) > 0)
    kde = by_method.get_group("kde_minimo")
    assert set(kde["estado"]) == {ESTADO_OK}
    assert set(kde["kernel"]) == {"gaussiano"}
    otsu = by_method.get_group("otsu_multinivel")
    assert set(otsu["nbins"]) == {256}


def test_run_threshold_task_reproducible():
    a = run_threshold_task(_task(_cuatrimodal()))
    b = run_threshold_task(_task(_cuatrimodal()))
    # Misma semilla, mismo resultado (NaN == NaN al comparar como DataFrame)
    pd.testing.assert_frame_equal(pd.DataFrame(a), pd.DataFrame(b))


def test_run_threshold_task_not_reached_keeps_rows():
    task = _task(_bimodal())
    task["kwargs"] = {**_TASK_KW, "factor_range": [1.0, 4.0]}
    rows = run_threshold_task(task)
    kde = [r for r in rows if r["metodo"] == "kde_minimo"]
    assert len(kde) == 3
    assert all(r["estado"] == ESTADO_NO_ALCANZADO for r in kde)
    assert all(np.isnan(r["umbral"]) for r in kde)


def test_build_threshold_tasks_filters():
    rng = np.random.default_rng(0)
    px = pd.concat(
        [
            pd.DataFrame(
                {
                    "fire_id": fire,
                    "estrato": "forestal",
                    "zona": zona,
                    "dnbr": rng.normal(size=n),
                    "bai": rng.normal(size=n),
                }
            )
            for fire, zona, n in (
                ("f1", "dentro", 50),
                ("f2", "dentro", 5),
                ("f1", "fuera", 20),
            )
        ],
        ignore_index=True,
    )
    decisions = pd.DataFrame(
        {
            "fire_id": ["f1", "f1", "f2", "f3"],
            "estrato": "forestal",
            "indice": ["dnbr", "bai", "dnbr", "dnbr"],
            "decision_final": ["multimodal", "unimodal", "multimodal", "multimodal"],
        }
    )
    tasks, skipped = build_threshold_tasks(
        px, decisions, zone="dentro", min_pixels=10, base_seed=1, kwargs={}
    )
    # Solo f1·dnbr: f1·bai es unimodal, f2 queda bajo el mínimo y f3 no tiene píxeles
    assert [t["key"] for t in tasks] == [
        {"fire_id": "f1", "estrato": "forestal", "indice": "dnbr"}
    ]
    assert tasks[0]["values"].size == 50  # solo zona 'dentro'
    assert [(s["fire_id"], s["n_pixeles"]) for s in skipped] == [("f2", 5), ("f3", 0)]
    again, _ = build_threshold_tasks(
        px, decisions, zone="dentro", min_pixels=10, base_seed=1, kwargs={}
    )
    assert tasks[0]["kwargs"]["seed"] == again[0]["kwargs"]["seed"]  # semilla estable
