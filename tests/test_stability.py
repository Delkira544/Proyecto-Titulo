"""Pruebas de la estabilidad de umbrales (ADR-0030), con valores calculados a mano."""

import numpy as np
import pandas as pd
import pytest

from burnsev.stability import (
    regional_median,
    relative_change,
    subsample_fraction,
    summarize_change,
)


def _table(rows):
    return pd.DataFrame(
        [
            {
                "estrato": s,
                "indice": "dnbr",
                "metodo": m,
                "corte_k": 1,
                "umbral": u,
                "estado": e,
            }
            for s, m, u, e in rows
        ]
    )


def test_subsample_fraction_is_deterministic_and_sized():
    x = np.arange(100.0)
    a = subsample_fraction(x, 0.9, 7)
    assert a.size == 90 and len(set(a)) == 90
    assert np.array_equal(a, subsample_fraction(x, 0.9, 7))
    assert not np.array_equal(a, subsample_fraction(x, 0.9, 8))
    assert np.all(np.diff(a) > 0)  # conserva el orden
    for bad in (0.0, 1.0, 1.5):
        with pytest.raises(ValueError):
            subsample_fraction(x, bad, 1)
    with pytest.raises(ValueError):
        subsample_fraction([1.0], 0.4, 1)


def test_regional_median_uses_only_valid_rows():
    table = _table(
        [
            ("forestal", "kde_minimo", 1.0, "ok"),
            ("forestal", "kde_minimo", 3.0, "ok"),
            ("forestal", "kde_minimo", 100.0, "no_alcanzado"),  # no cuenta
            ("forestal", "kde_minimo", np.nan, "ok"),  # no finito: no cuenta
            ("otras", "kde_minimo", 5.0, "ok"),
        ]
    )
    out = regional_median(table).set_index("estrato")
    assert out.loc["forestal", "mediana"] == 2.0
    assert out.loc["forestal", "n_incendios"] == 2
    assert out.loc["otras", "n_incendios"] == 1
    with pytest.raises(ValueError):
        regional_median(table.drop(columns="umbral"))


def test_relative_change_hand_values():
    reps = [
        regional_median(_table([("forestal", "kde_minimo", v, "ok")] * 1))
        for v in (0.4, 0.5, 0.6)
    ]
    out = relative_change(reps).iloc[0]
    # (0,6 - 0,4) / 0,5 = 0,4
    assert out["cambio_relativo"] == pytest.approx(0.4)
    assert out["repeticiones"] == 3 and out["minimo"] == 0.4 and out["maximo"] == 0.6


def test_relative_change_edge_cases():
    zero = [
        regional_median(_table([("forestal", "otsu_multinivel", v, "ok")]))
        for v in (-1.0, 0.0, 1.0)
    ]
    assert np.isnan(relative_change(zero).iloc[0]["cambio_relativo"])  # mediana 0
    single = [regional_median(_table([("forestal", "otsu_multinivel", 1.0, "ok")]))]
    assert np.isnan(relative_change(single).iloc[0]["cambio_relativo"])
    same = [
        regional_median(_table([("forestal", "otsu_multinivel", 2.0, "ok")]))
        for _ in range(4)
    ]
    assert relative_change(same).iloc[0]["cambio_relativo"] == 0  # sin azar
    with pytest.raises(ValueError):
        relative_change([])


def test_summary_counts_sensitive_cuts_by_scope():
    change = pd.DataFrame(
        {
            "estrato": ["forestal", "forestal", "otras", "urbano"],
            "metodo": ["kde_minimo"] * 4,
            "cambio_relativo": [0.05, 0.30, np.nan, 0.50],
        }
    )
    out = summarize_change(
        change, limit=0.10, main_strata=["forestal", "otras"]
    ).set_index("ambito")
    assert out.loc["principal", "cortes"] == 2  # el NaN no cuenta
    assert out.loc["principal", "sensibles"] == 1
    assert out.loc["principal", "maximo"] == pytest.approx(0.30)
    assert out.loc["otros", "sensibles"] == 1
    with pytest.raises(ValueError):
        summarize_change(change, limit=0, main_strata=["forestal"])
