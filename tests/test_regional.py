"""Pruebas del umbral regional (mediana, IQR, CV) y del leave-one-out (HU-02.2)."""

import numpy as np
import pandas as pd
import pytest

from burnsev.regional import (
    ESTADO_ESTABLE,
    ESTADO_INESTABLE,
    ESTADO_INSUFICIENTE,
    aggregate_combination,
    leave_one_out,
    summarize_thresholds,
)


def _table(
    values_by_cut, *, metodo="otsu_multinivel", indice="dnbr", estrato="forestal"
):
    rows = []
    for k, values in values_by_cut.items():
        for i, v in enumerate(values):
            rows.append(
                {
                    "fire_id": f"f{i}",
                    "estrato": estrato,
                    "indice": indice,
                    "metodo": metodo,
                    "corte_k": k,
                    "umbral": v,
                    "estado": "ok" if np.isfinite(v) else "no_alcanzado",
                }
            )
    return pd.DataFrame(rows)


def test_summary_known_values():
    # [0.2..0.6]: mediana 0.4, Q1 0.3, Q3 0.5, media 0.4, sd = sqrt(0.025)
    df = _table({1: [0.2, 0.3, 0.4, 0.5, 0.6]})
    row = summarize_thresholds(df, min_fires=3, cv_max=0.5).iloc[0]
    assert row["n_incendios"] == 5
    assert row["mediana"] == pytest.approx(0.4)
    assert row["iqr"] == pytest.approx(0.2)
    assert row["cv"] == pytest.approx(np.sqrt(0.025) / 0.4)
    assert row["iqr_rel"] == pytest.approx(0.5)
    assert row["estado_corte"] == ESTADO_ESTABLE


def test_summary_stable_vs_unstable_around_cv_limit():
    df = _table({1: [0.2, 0.3, 0.4, 0.5, 0.6]})  # cv ~ 0.395
    assert (
        summarize_thresholds(df, min_fires=3, cv_max=0.30).iloc[0]["estado_corte"]
        == ESTADO_INESTABLE
    )
    assert (
        summarize_thresholds(df, min_fires=3, cv_max=0.40).iloc[0]["estado_corte"]
        == ESTADO_ESTABLE
    )


def test_summary_insufficient_and_not_reached_are_not_filled():
    df = _table({1: [0.5, np.nan, np.nan, 0.6]})  # 2 ok, 2 no alcanzados
    row = summarize_thresholds(df, min_fires=3, cv_max=0.2).iloc[0]
    assert row["n_incendios"] == 2
    assert row["n_no_alcanzado"] == 2
    assert row["estado_corte"] == ESTADO_INSUFICIENTE
    assert np.isnan(row["mediana"]) and np.isnan(row["cv"])


def test_summary_rejects_bad_arguments():
    df = _table({1: [0.2, 0.3, 0.4]})
    with pytest.raises(ValueError):
        summarize_thresholds(df, min_fires=1, cv_max=0.2)
    with pytest.raises(ValueError):
        summarize_thresholds(df, min_fires=3, cv_max=0)
    with pytest.raises(ValueError, match="columnas"):
        summarize_thresholds(df.drop(columns="umbral"), min_fires=3, cv_max=0.2)


def test_combination_needs_all_cuts_stable():
    tight = [0.50, 0.51, 0.49, 0.50, 0.52]
    wide = [0.1, 0.5, 0.9, 0.2, 1.4]
    both_ok = summarize_thresholds(
        _table({1: tight, 2: [v + 1 for v in tight]}), min_fires=3, cv_max=0.2
    )
    assert aggregate_combination(both_ok).iloc[0]["estado"] == ESTADO_ESTABLE

    mixed = summarize_thresholds(_table({1: tight, 2: wide}), min_fires=3, cv_max=0.2)
    combo = aggregate_combination(mixed).iloc[0]
    assert combo["estado"] == ESTADO_INESTABLE
    assert combo["cortes_inestables"] == "2"

    short = summarize_thresholds(_table({1: [0.5, 0.6]}), min_fires=3, cv_max=0.2)
    assert aggregate_combination(short).iloc[0]["estado"] == ESTADO_INSUFICIENTE


def test_loo_identifies_influential_fire():
    # mediana completa 0.4; sin el valor 0.2 -> mediana de [0.3,0.4,0.5,0.6] = 0.45
    df = _table({1: [0.2, 0.3, 0.4, 0.5, 0.6]})
    iterations, summary = leave_one_out(df, min_fires=3)
    assert len(iterations) == 5
    row = iterations.loc[iterations["fire_omitido"] == "f0"].iloc[0]
    assert row["mediana_sin"] == pytest.approx(0.45)
    assert row["desviacion_abs"] == pytest.approx(0.05)
    assert row["desviacion_rel"] == pytest.approx(0.125)
    s = summary.iloc[0]
    assert s["n_iteraciones"] == 5
    assert s["loo_min"] == pytest.approx(0.35)
    assert s["loo_max"] == pytest.approx(0.45)
    assert s["desv_abs_max"] == pytest.approx(0.05)
    assert s["fire_mas_influyente"] in {"f0", "f1", "f3", "f4"}


def test_loo_skips_insufficient_and_checks_cut_order():
    ok = _table({1: [0.2, 0.3, 0.4, 0.5], 2: [0.5, 0.6, 0.7, 0.8]})
    few = _table({1: [0.2, 0.3]}, indice="bai")
    iterations, summary = leave_one_out(pd.concat([ok, few]), min_fires=3)
    assert set(iterations["indice"]) == {"dnbr"}
    assert iterations["orden_conservado"].to_numpy().all()
    assert (summary["iteraciones_orden_roto"] == 0).all()

    # cortes cruzados: el corte 2 queda por debajo del 1 -> orden roto
    crossed = _table({1: [0.5, 0.6, 0.7, 0.8], 2: [0.2, 0.3, 0.4, 0.5]})
    it2, sum2 = leave_one_out(crossed, min_fires=3)
    assert not it2["orden_conservado"].to_numpy().any()
    assert (sum2["iteraciones_orden_roto"] == 4).all()


def test_loo_empty_result_keeps_schema():
    iterations, summary = leave_one_out(_table({1: [0.2, 0.3]}), min_fires=3)
    assert iterations.empty and summary.empty
    assert "fire_mas_influyente" in summary.columns


def test_results_are_deterministic():
    df = _table({1: [0.2, 0.3, 0.4, 0.5, 0.6], 2: [0.6, 0.7, 0.9, 1.0, 1.2]})
    a = summarize_thresholds(df, min_fires=3, cv_max=0.2)
    b = summarize_thresholds(df.sample(frac=1, random_state=0), min_fires=3, cv_max=0.2)
    pd.testing.assert_frame_equal(a, b)
