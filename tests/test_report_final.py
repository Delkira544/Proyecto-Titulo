"""Pruebas de las tablas del informe final, con datos sintéticos pequeños."""

import pandas as pd
import pytest

from burnsev import report_final as rf


def test_escape_and_thousands():
    assert rf.escape("a_b & 5% #1") == "a\\_b \\& 5\\% \\#1"
    assert rf.thousands(2657343) == "2\\,657\\,343"


def test_longtable_has_header_caption_label_and_checks_width():
    text = rf.longtable(["A", "B"], [["1", "2"]], "lr", caption="C", label="l:x")
    assert "\\endfirsthead" in text and "\\caption{C}\\label{l:x}" in text
    assert "1 & 2 \\\\" in text
    with pytest.raises(ValueError):
        rf.longtable(["A", "B"], [["1"]], "lr", caption="C", label="x")


def test_fire_table_escapes_names_and_sorts():
    frame = pd.DataFrame(
        [
            {
                "fire_id": f"bio2022-00{i}",
                "comuna": "A_B",
                "fecha_inicio": "x",
                "fecha_pre": "y",
                "fecha_post": "z",
                "superficie_ha": 210.25,
                "nubosidad_pre_pct": 0.0,
                "nubosidad_post_pct": 1.5,
            }
            for i in (2, 1)
        ]
    )
    text = rf.table_fires(frame)
    assert text.index("bio2022-001") < text.index("bio2022-002")
    assert "A\\_B" in text and "210,2" in text


def test_class_areas_percentages_of_classed_area():
    rows = [
        {
            "aoi": "todas",
            "uso": "todos",
            "indice": i,
            "estrategia": s,
            "metodo": "cortes_publicados"
            if s == "internacional"
            else "otsu_multinivel",
            "clase": k,
            "hectareas": h,
        }
        for i in ("dnbr", "rdnbr")
        for s in ("internacional", "regional", "adhoc")
        for k, h in ((0, 99.0), (1, 60.0), (2, 20.0), (3, 10.0), (4, 10.0))
    ]
    text = rf.table_class_areas(pd.DataFrame(rows))
    assert "60,0 & 20,0 & 10,0 & 10,0 & 100" in text  # la clase 0 no cuenta


def test_disagreement_by_use_requires_every_pair():
    with pytest.raises(ValueError):
        rf.table_disagreement_by_use(
            pd.DataFrame(
                columns=[
                    "grupo",
                    "aoi",
                    "uso",
                    "dominio",
                    "indice",
                    "estrategia_a",
                    "estrategia_b",
                ]
            )
        )


def test_commune_name_restores_accents_and_keeps_unknown_names():
    assert rf.commune_name("Tom__") == "Tomé"
    assert rf.commune_name("Alto Biob__o") == "Alto Biobío"
    assert rf.commune_name("Yumbel") == "Yumbel"
