"""Pruebas del contraste del corte 1 con la zona no quemada."""

import numpy as np
import pandas as pd
import pytest

from burnsev.unburned import contrast_first_cut, unburned_stats


def _pixels():
    return pd.DataFrame(
        {
            "fire_id": ["f1"] * 5,
            "estrato": ["forestal"] * 5,
            "zona": ["fuera"] * 3 + ["dentro"] * 2,
            "dnbr": [0.0, 0.1, 0.2, 9.0, 9.0],
        }
    )


def test_unburned_stats_hand_values_ignore_inside():
    out = unburned_stats(_pixels(), ["dnbr"], zone="fuera", n_sd=2, min_pixels=3)
    row = out.iloc[0]
    assert row["n_pixeles"] == 3
    assert row["media"] == pytest.approx(0.1)
    assert row["desv"] == pytest.approx(0.1)
    assert row["limite_no_quemado"] == pytest.approx(0.3)


def test_unburned_stats_min_pixels_and_bad_params():
    assert unburned_stats(_pixels(), ["dnbr"], zone="fuera", n_sd=2, min_pixels=4).empty
    with pytest.raises(ValueError):
        unburned_stats(_pixels(), ["dnbr"], zone="fuera", n_sd=0, min_pixels=3)


def test_contrast_first_cut_differences():
    stats = unburned_stats(_pixels(), ["dnbr"], zone="fuera", n_sd=2, min_pixels=3)
    per_fire = pd.DataFrame(
        {
            "fire_id": ["f1", "f1"],
            "estrato": ["forestal"] * 2,
            "indice": ["dnbr"] * 2,
            "metodo": ["otsu_multinivel"] * 2,
            "corte_k": [1, 2],
            "umbral": [0.25, 0.5],
            "estado": ["ok", "ok"],
        }
    )
    regional = pd.DataFrame(
        {
            "estrato": ["forestal"],
            "indice": ["dnbr"],
            "metodo": ["kde_minimo"],
            "corte_k": [1],
            "mediana": [np.nan],
        }
    )
    out = contrast_first_cut(
        stats, per_fire, regional, {"dnbr": 0.4}, recommended_pixels=5000
    ).set_index("origen_corte")
    assert set(out.index) == {"otsu_multinivel_por_incendio", "internacional"}
    assert out.loc["otsu_multinivel_por_incendio", "diferencia_mediana"] == (
        pytest.approx(-0.05)
    )
    assert out.loc["internacional", "proporcion_corte_sobre_limite"] == 1.0
    assert out.loc["internacional", "n_bajo_muestra_recomendada"] == 1
