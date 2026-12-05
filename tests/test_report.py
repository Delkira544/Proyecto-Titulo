"""Pruebas de las tablas y cifras del informe, con tablas sintéticas pequeñas."""

import numpy as np
import pandas as pd
import pytest

from burnsev import report


def test_number_formats_use_decimal_comma_and_handle_missing():
    assert report.num(0.9291, 1, scale=100) == "92,9"
    assert report.num(-0.8, 1) == "$-$0,8"
    assert report.num(np.nan) == "--" and report.num(None) == "--"
    assert report.percent(0.5) == "50,0"
    assert report.interval(0.036, 0.063, 2) == "[3,60;\\,6,30]"


def test_p_value_notation():
    assert report.p_value(0.0123) == "0,012"
    assert report.p_value(9.6e-13) == "$<10^{-12}$"  # 9,6e-13 < 1e-12
    assert report.p_value(3.7e-14) == "$<10^{-13}$"
    assert report.p_value(float("nan")) == "--"
    assert report.p_value(0.0) == "$<10^{-300}$"  # desbordamiento inferior


def test_tabular_requires_consistent_columns():
    text = report.tabular(["A", "B"], [["1", "2"]], "lr")
    assert "\\toprule" in text and "1 & 2 \\\\" in text and text.endswith("\n")
    with pytest.raises(ValueError):
        report.tabular(["A", "B"], [["1"]], "lr")
    with pytest.raises(ValueError):
        report.tabular(["A", "B"], [["1", "2"]], "l")


def test_pick_fails_unless_exactly_one_row():
    frame = pd.DataFrame({"a": [1, 1, 2]})
    assert report._pick(frame, a=2).a == 2
    with pytest.raises(ValueError):
        report._pick(frame, a=1)
    with pytest.raises(ValueError):
        report._pick(frame, a=3)


def _decisions():
    rows = []
    for index in ("dnbr", "rdnbr"):
        for comp, kind in (
            ("regional_vs_internacional", "superioridad"),
            ("regional_vs_ad_hoc", "equivalencia"),
        ):
            rows.append(
                {
                    "indice": index,
                    "comparacion": comp,
                    "tipo": kind,
                    "diferencia": 0.05,
                    "ic95_inf": 0.04,
                    "ic95_sup": 0.06,
                    "p_ajustado": 1e-9,
                    "decision": "demostrada",
                }
            )
    return pd.DataFrame(rows)


def test_decision_table_values_and_rows():
    text = report.table_decisions(_decisions())
    assert text.count("\\\\") == 5  # encabezado + cuatro filas
    assert "5,00" in text and "[4,00;\\,6,00]" in text and "Demostrada" in text
    assert "$<10^{-9}$" in text


def test_macro_names_are_letters_only_and_file_is_well_formed():
    out = report.macro_file({"GlobalRegionalDnbr": "92,9"})
    assert "\\providecommand{\\cifraGlobalRegionalDnbr}{92,9}" in out
    assert "Generado por el flujo" in out


def test_macro_names_are_validated():
    report.validate_macro_names({"GlobalRegionalDnbr": "1"})
    for bad in ("Global_Regional", "Global2", "Global Regional"):
        with pytest.raises(ValueError):
            report.validate_macro_names({bad: "1"})


def test_stability_counts_by_criterion():
    regional = pd.DataFrame(
        {
            "metodo": ["otsu_multinivel"] * 4 + ["kde_minimo"],
            "indice": ["dnbr", "dnbr", "rdnbr", "rdnbr", "dnbr"],
            "estrato": ["forestal", "otras", "forestal", "urbano", "forestal"],
            "cv": [0.15, 0.22, 0.28, 0.10, 0.05],
            "iqr_rel": [0.30, 0.10, 0.10, 0.10, 0.10],
        }
    )
    # solo cuentan las filas de Otsu en forestal y otras: tres cortes
    n = report.stability_counts(regional)
    assert n == {"cortes": 3, "cv_020": 1, "cv_025": 2, "cv_030": 3, "iqr_020": 2}
    macros = report.stability_macros(regional)
    assert macros["InestablesCvVeinte"] == "2"
    report.validate_macro_names(macros)


def test_cv_comparison_places_published_and_own_values():
    regional = pd.DataFrame(
        [
            {
                "metodo": "otsu_multinivel",
                "indice": i,
                "estrato": e,
                "corte_k": k,
                "cv": 0.1 * k,
            }
            for i in ("dnbr", "rdnbr")
            for e in ("forestal", "otras")
            for k in (1, 2, 3)
        ]
    )
    text = report.table_cv_comparison(
        regional, {"dnbr": [1.32, 0.23, 0.17], "rdnbr": [1.69, 0.27, 0.11]}
    )
    assert text.count("Este trabajo") == 4 and text.count("Parks") == 2
    assert "1,32 & 0,23 & 0,17" in text and "0,10 & 0,20 & 0,30" in text
