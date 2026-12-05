"""Pruebas del desacuerdo entre mapas y de las diferencias de cortes (ADR-0029).

Los valores esperados se calcularon a mano. La prueba de punta a punta usa
rásteres sintéticos pequeños y los dos scripts de la etapa 15.
"""

import runpy
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import rasterio
from rasterio.transform import from_origin

from burnsev.disagreement import (
    components,
    crosstab,
    map_name,
    restrict_to_burned,
    threshold_differences,
)

ROOT = Path(__file__).resolve().parents[1]

# 100 píxeles. Filas = primer mapa, columnas = segundo.
HAND = np.array(
    [
        [40, 5, 0, 0],
        [10, 20, 0, 0],
        [0, 0, 10, 10],
        [0, 0, 0, 5],
    ]
)


def test_crosstab_counts_only_valid_pairs():
    first = np.array([1, 1, 2, 4, 0, 3])
    second = np.array([1, 2, 2, 3, 1, 0])  # los pares con 0 se ignoran
    got = crosstab(first, second)
    assert got.sum() == 4
    assert got[0, 0] == 1 and got[0, 1] == 1 and got[1, 1] == 1 and got[3, 2] == 1
    with pytest.raises(ValueError):
        crosstab(np.ones(3), np.ones(4))
    with pytest.raises(ValueError):
        crosstab(np.ones(3), np.ones(3), classes=[2, 1])


def test_components_match_hand_values():
    out = components(HAND)
    # diagonal 75 de 100; filas 45, 30, 20, 5; columnas 50, 25, 10, 15
    assert out["pixeles"] == 100 and out["discordantes"] == 25
    assert out["desacuerdo_total"] == pytest.approx(0.25)
    assert out["desacuerdo_cantidad"] == pytest.approx(0.15)  # (5+5+10+10)/2
    assert out["desacuerdo_asignacion"] == pytest.approx(0.10)  # mín: 5, 5, 0, 0
    assert out["proporcion_adyacentes"] == pytest.approx(1.0)
    # +1 (5 píxeles) -1 (10) +1 (10) = +5 sobre 100
    assert out["diferencia_media_clase"] == pytest.approx(0.05)


def test_identity_total_equals_quantity_plus_allocation():
    rng = np.random.default_rng(20260101)
    for _ in range(50):
        counts = rng.integers(0, 40, size=(4, 4))
        if counts.sum() == 0:
            continue
        out = components(counts)  # lanza ValueError si D != Q + A
        assert out["desacuerdo_total"] == pytest.approx(
            out["desacuerdo_cantidad"] + out["desacuerdo_asignacion"]
        )


def test_identical_maps_and_non_adjacent_and_empty():
    perfect = components(np.diag([30, 20, 10, 5]))
    assert perfect["desacuerdo_total"] == 0
    assert np.isnan(perfect["proporcion_adyacentes"])
    far = components([[0, 0, 0, 5], [0, 0, 0, 0], [0, 0, 0, 0], [5, 0, 0, 0]])
    assert far["proporcion_adyacentes"] == 0
    assert far["desacuerdo_cantidad"] == 0  # mismas cantidades, otra ubicación
    assert far["desacuerdo_asignacion"] == pytest.approx(1.0)
    empty = components(np.zeros((4, 4)))
    assert empty["pixeles"] == 0 and np.isnan(empty["desacuerdo_total"])
    with pytest.raises(ValueError):
        components(np.ones((3, 4)))
    with pytest.raises(ValueError):
        components(-np.ones((4, 4)))


def test_restrict_to_burned_removes_only_the_unburned_cell():
    out = restrict_to_burned(HAND)
    assert out[0, 0] == 0 and out.sum() == 60
    assert HAND[0, 0] == 40  # no modifica la entrada
    got = components(out)
    # diagonal 35 de 60
    assert got["desacuerdo_total"] == pytest.approx(25 / 60)


def test_map_name_ignores_method_for_international():
    assert map_name("dnbr", "internacional", "kde_minimo") == (
        "dnbr__internacional__cortes_publicados"
    )
    assert map_name("dnbr", "ad_hoc", "kde_minimo") == "dnbr__adhoc__kde_minimo"


def test_threshold_differences_hand_values():
    key = {"indice": "dnbr", "estrato": "forestal", "metodo": "otsu_multinivel"}
    adhoc = pd.DataFrame(
        [
            {"fire_id": "e1", **key, "corte_k": 1, "umbral": 0.30, "estado": "ok"},
            {"fire_id": "e1", **key, "corte_k": 2, "umbral": 0.50, "estado": "ok"},
            {
                "fire_id": "e1",
                "indice": "bai",
                "estrato": "forestal",
                "metodo": "otsu_multinivel",
                "corte_k": 1,
                "umbral": 100.0,
                "estado": "ok",
            },
        ]
    )
    regional = pd.DataFrame(
        [
            {
                **key,
                "corte_k": 1,
                "mediana": 0.20,
                "q1": 0.15,
                "q3": 0.25,
                "iqr": 0.10,
                "cv": 0.3,
                "estado_corte": "inestable",
            },
            {
                **key,
                "corte_k": 2,
                "mediana": 0.40,
                "q1": 0.30,
                "q3": 0.55,
                "iqr": 0.25,
                "cv": 0.1,
                "estado_corte": "estable",
            },
        ]
    )
    stability = pd.DataFrame(
        [{**key, "corte_k": k, "desv_rel_max": 0.05} for k in (1, 2)]
    )
    out = threshold_differences(
        adhoc, regional, stability, {"dnbr": [0.10, 0.27, 0.66]}
    ).set_index(["indice", "corte_k"])
    first = out.loc["dnbr", 1]
    assert first.corte_internacional == pytest.approx(0.10)
    assert first.dif_regional_internacional == pytest.approx(0.10)
    assert first.dif_adhoc_internacional == pytest.approx(0.20)
    assert first.dif_adhoc_regional == pytest.approx(0.10)
    assert first.dif_adhoc_regional_en_iqr == pytest.approx(1.0)
    assert first.dentro_iqr_adhoc is not pd.NA and not first.dentro_iqr_adhoc
    assert not first.dentro_iqr_internacional  # 0,10 < Q1 = 0,15
    second = out.loc["dnbr", 2]
    assert second.dentro_iqr_adhoc  # 0,50 en [0,30; 0,55]
    assert not second.dentro_iqr_internacional  # 0,27 < Q1 = 0,30
    assert second.regional_loo_desv_rel_max == pytest.approx(0.05)
    bai = out.loc["bai", 1]  # sin corte internacional ni regional: nada se inventa
    assert np.isnan(bai.corte_internacional) and np.isnan(bai.dif_adhoc_regional)
    assert bai.dentro_iqr_adhoc is pd.NA
    with pytest.raises(ValueError):
        threshold_differences(adhoc.drop(columns="umbral"), regional, stability, {})


# --- punta a punta con rásteres sintéticos ---------------------------------

CRS = "EPSG:32719"
SHAPE = (10, 10)
TRANSFORM = from_origin(100_000, 5_900_000, 20, 20)


class _Params(dict):
    __getattr__ = dict.__getitem__


def _write(path: Path, bands: dict[str, np.ndarray]) -> None:
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=SHAPE[0],
        width=SHAPE[1],
        count=len(bands),
        dtype="uint8",
        crs=CRS,
        transform=TRANSFORM,
    ) as dst:
        for k, (name, data) in enumerate(bands.items(), start=1):
            dst.write(data.astype("uint8"), k)
            dst.set_band_description(k, name)


@pytest.fixture(scope="module")
def maps_output(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("severidad")
    ones = np.ones(SHAPE)
    regional = ones.copy()
    regional[0:2, 0:5] = 2  # 10 píxeles forestales con severidad baja
    regional[:, 9] = 4  # columna urbana: debe quedar fuera
    hole = ones.copy()
    hole[5:, :] = 0  # sin clase en la mitad inferior
    estrato = np.full(SHAPE, 3)
    estrato[:, 0:5] = 1  # forestal
    estrato[:, 9] = 2  # urbano
    severity = tmp / "sev.tif"
    _write(
        severity,
        {
            "dnbr__internacional__cortes_publicados": ones,
            "dnbr__regional__otsu_multinivel": regional,
            "dnbr__adhoc__otsu_multinivel": ones,
            "dnbr__regional__kde_minimo": regional,
            "dnbr__adhoc__kde_minimo": ones,
            "bai__regional__otsu_multinivel": hole,
            "bai__adhoc__otsu_multinivel": ones,
        },
    )
    labels = tmp / "lab.tif"
    _write(labels, {"estrato": estrato, "zona": ones})
    out = types.SimpleNamespace(
        differences=str(tmp / "dif.csv"),
        crosstabs=str(tmp / "cruce.csv"),
        areas=str(tmp / "areas.csv"),
        metadata=str(tmp / "meta.json"),
    )
    runpy.run_path(
        str(ROOT / "workflow/scripts/15_compare_severity_maps.py"),
        init_globals={
            "snakemake": types.SimpleNamespace(
                input=types.SimpleNamespace(
                    severity=[str(severity)], labels=[str(labels)]
                ),
                output=out,
                params=_Params(
                    fire_ids=["emsr2026-001"],
                    pairs=[
                        ["regional", "internacional"],
                        ["regional", "ad_hoc"],
                        ["internacional", "ad_hoc"],
                    ],
                    index_names=["dnbr", "bai"],
                    main_indices=["dnbr"],
                    main_method="otsu_multinivel",
                    sensitivity_method="kde_minimo",
                    strata=["forestal", "otras"],
                    strata_codes={"forestal": 1, "urbano": 2, "otras": 3},
                ),
                log=[str(tmp / "log.txt")],
            )
        },
    )
    return {
        "differences": pd.read_csv(out.differences),
        "crosstabs": pd.read_csv(out.crosstabs),
        "areas": pd.read_csv(out.areas),
    }


def _row(frame, **query):
    sel = pd.Series(True, index=frame.index)
    for key, value in query.items():
        sel &= frame[key] == value
    assert sel.sum() == 1, query
    return frame[sel].iloc[0]


BASE = {
    "indice": "dnbr",
    "metodo": "otsu_multinivel",
    "estrategia_a": "regional",
    "estrategia_b": "internacional",
    "aoi": "todas",
    "dominio": "todos",
}


def test_forest_disagreement_known(maps_output):
    row = _row(maps_output["differences"], uso="forestal", **BASE)
    # 50 píxeles; la regional asigna «baja» a 10 y la internacional a ninguno
    assert row.pixeles == 50 and row.discordantes == 10
    assert row.desacuerdo_total == pytest.approx(0.2)
    assert row.desacuerdo_cantidad == pytest.approx(0.2)
    assert row.desacuerdo_asignacion == pytest.approx(0.0)
    assert row.proporcion_adyacentes == pytest.approx(1.0)
    assert row.diferencia_media_clase == pytest.approx(-0.2)  # segundo menos primero
    assert row.cobertura == pytest.approx(1.0)


def test_urban_column_is_excluded_and_totals_add_up(maps_output):
    row = _row(maps_output["differences"], uso="todos", **BASE)
    assert row.pixeles == 90  # sin la columna urbana (código 2)
    assert row.discordantes == 10
    assert row.desacuerdo_total == pytest.approx(10 / 90)
    burned = _row(
        maps_output["differences"],
        uso="todos",
        **{**BASE, "dominio": "quemado_en_alguno"},
    )
    assert burned.pixeles == 10 and burned.desacuerdo_total == pytest.approx(1.0)


def test_identical_maps_and_missing_international_for_bai(maps_output):
    same = _row(
        maps_output["differences"],
        uso="todos",
        **{**BASE, "estrategia_a": "internacional", "estrategia_b": "ad_hoc"},
    )
    assert same.desacuerdo_total == 0
    diff = maps_output["differences"]
    bai = diff[diff.indice == "bai"]
    assert set(bai.estrategia_a) == {"regional"} and set(bai.estrategia_b) == {"ad_hoc"}
    assert set(bai.grupo) == {"descriptivo_bai_mirbi"}


def test_coverage_reports_map_with_holes(maps_output):
    row = _row(
        maps_output["differences"],
        **{**BASE, "indice": "bai", "estrategia_b": "ad_hoc"},
        uso="todos",
    )
    assert row.cobertura == pytest.approx(0.5, abs=0.02)  # 45 de 90


def test_crosstab_and_areas_are_consistent(maps_output):
    cross = maps_output["crosstabs"]
    q = (cross.indice == "dnbr") & (cross.metodo == "otsu_multinivel")
    q &= (cross.estrategia_a == "regional") & (cross.estrategia_b == "internacional")
    q &= (cross.aoi == "todas") & (cross.uso == "todos")
    cell = cross[q].set_index(["clase_a", "clase_b"]).pixeles
    assert cell[(1, 1)] == 80 and cell[(2, 1)] == 10 and cell.sum() == 90
    areas = maps_output["areas"]
    area = _row(
        areas,
        indice="dnbr",
        estrategia="regional",
        metodo="otsu_multinivel",
        aoi="todas",
        uso="forestal",
        clase=2,
    )
    assert area.pixeles == 10 and area.hectareas == pytest.approx(10 * 0.04)
