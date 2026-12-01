"""Prueba de punta a punta con datos sintéticos: dominios -> sorteo -> etiquetado
-> exactitud (scripts de las etapas 12 y 13). No lee datos reales.

La referencia es un rectángulo conocido; un mapa la copia exactamente y los otros
tienen errores o huecos, así se conocen los resultados esperados.
"""

import json
import runpy
import types
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
CRS = "EPSG:32719"
SHAPE = (120, 160)
TRANSFORM = from_origin(100_000, 5_900_000, 20, 20)
MAPS = (
    [
        f"{i}__{s}__{m}"
        for i in ("dnbr", "rdnbr")
        for s, m in (
            ("internacional", "cortes_publicados"),
            ("regional", "otsu_multinivel"),
            ("adhoc", "otsu_multinivel"),
        )
    ]
    + [
        f"{i}__{s}__kde_minimo"
        for i in ("dnbr", "rdnbr")
        for s in ("regional", "adhoc")
    ]
    + ["bai__regional__kde_minimo"]
)


class _Params(dict):
    __getattr__ = dict.__getitem__


def _run(script: str, **parts) -> None:
    snk = types.SimpleNamespace(**parts)
    runpy.run_path(
        str(ROOT / "workflow/scripts" / script), init_globals={"snakemake": snk}
    )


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
        tiled=True,
        blockxsize=256,
        blockysize=256,
    ) as dst:
        for k, (name, data) in enumerate(bands.items(), start=1):
            dst.write(data.astype("uint8"), k)
            dst.set_band_description(k, name)


@pytest.fixture(scope="module")
def outputs(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("exactitud")
    fire = "emsr2026-001"
    # referencia: columnas 40 a 99 quemadas (bordes en límites de píxel)
    reference = box(
        100_000 + 40 * 20, 5_900_000 - 120 * 20, 100_000 + 100 * 20, 5_900_000
    )
    ref_path = tmp / "ref.gpkg"
    gpd.GeoDataFrame({"fire_id": [fire]}, geometry=[reference], crs=CRS).to_file(
        ref_path
    )
    truth = np.zeros(SHAPE, bool)
    truth[:, 40:100] = True
    exact = np.where(truth, 3, 1)
    bands = {name: exact.copy() for name in MAPS}
    # el internacional de dNBR marca además como quemado las columnas 100-119
    wide = exact.copy()
    wide[:, 100:120] = 2
    bands["dnbr__internacional__cortes_publicados"] = wide
    hole = exact.copy()
    hole[60:, :] = 0  # mapa sin clase en la mitad inferior
    bands["bai__regional__kde_minimo"] = hole
    severity = tmp / f"s2l2a_{fire}_severidad_20260101.tif"
    _write(severity, bands)
    labels = tmp / f"s2l2a_{fire}_estrato_20260101.tif"
    _write(labels, {"estrato": np.ones(SHAPE), "zona": np.ones(SHAPE)})
    log = [str(tmp / "log.txt")]

    domain = tmp / f"s2l2a_{fire}_dominio_20260101.tif"
    _run(
        "12_build_sampling_domain.py",
        input=types.SimpleNamespace(
            severity=str(severity), labels=str(labels), reference=str(ref_path)
        ),
        output=[str(domain)],
        params=_Params(
            indices=["dnbr", "rdnbr"],
            strategies={
                "internacional": ["internacional", "cortes_publicados"],
                "regional": ["regional", "otsu_multinivel"],
                "ad_hoc": ["adhoc", "otsu_multinivel"],
            },
            strata_codes={"forestal": 1},
            width_px=1,
            sub=10,
            majority=0.5,
            crs=CRS,
        ),
        wildcards=types.SimpleNamespace(fire_id=fire),
        log=log,
    )
    with rasterio.open(domain) as src:
        dom = src.read(1)
    n_int, n_edge = int((dom == 1).sum()), int((dom == 2).sum())
    allocation = tmp / "reparto.csv"
    pd.DataFrame(
        [
            {
                "fire_id": fire,
                "aoi": "001",
                "uso": "forestal",
                "N": n_int,
                "n": 600,
                "N_borde": n_edge,
                "n_borde": 120,
            }
        ]
    ).to_csv(allocation, index=False)
    sample = tmp / "muestra.csv"
    _run(
        "12_draw_validation_sample.py",
        input=types.SimpleNamespace(
            domains=[str(domain)], labels=[str(labels)], allocation=str(allocation)
        ),
        output=types.SimpleNamespace(points=str(sample), metadata=str(tmp / "m.json")),
        params=_Params(strata_codes={"forestal": 1}, seed=1, seed_key="prueba"),
        log=log,
    )
    labelled = tmp / "etiquetados.csv"

    class _Outputs(list):
        pass

    _run(
        "13_label_validation_sample.py",
        input=types.SimpleNamespace(
            points=str(sample),
            reference=str(ref_path),
            severity=[str(severity)],
            labels=[str(labels)],
        ),
        output=_Outputs([str(labelled)]),
        params=_Params(sub=10, majority=0.5, width_px=1, extra_widths=[0, 2], crs=CRS),
        log=log,
    )
    out = types.SimpleNamespace(
        metrics=str(tmp / "metricas.csv"),
        matrices=str(tmp / "matrices.csv"),
        counts=str(tmp / "conteo.csv"),
        metadata=str(tmp / "meta.json"),
    )
    _run(
        "13_compute_accuracy.py",
        input=types.SimpleNamespace(points=str(labelled)),
        output=out,
        params=_Params(
            main_width=1,
            extra_widths=[0, 2],
            confidence=0.95,
            minimum_class=50,
            main_indices=["dnbr", "rdnbr"],
            main_methods={
                "internacional": "cortes_publicados",
                "regional": "otsu_multinivel",
                "adhoc": "otsu_multinivel",
            },
        ),
        log=log,
    )
    thresholds = tmp / "umbrales.csv"
    pd.DataFrame(
        [
            {
                "indice": index,
                "comparacion": f"regional_vs_{other}",
                "tipo": kind,
                "paso_holm": step,
                "umbral_calibrado": 0.004,
            }
            for index in ("dnbr", "rdnbr")
            for other, kind in (
                ("internacional", "superioridad"),
                ("ad_hoc", "equivalencia"),
            )
            for step in (1, 2, 3, 4)
        ]
    ).to_csv(thresholds, index=False)
    disagreement = tmp / "psi.csv"
    pd.DataFrame(
        [
            {"comparacion": f"{i}: regional vs {o}", "discrepancia": 0.1}
            for i in ("dnbr", "rdnbr")
            for o in ("internacional", "ad_hoc")
        ]
    ).to_csv(disagreement, index=False)
    compared = types.SimpleNamespace(
        decisions=str(tmp / "decisiones.csv"),
        mcnemar=str(tmp / "mcnemar.csv"),
        descriptive=str(tmp / "descriptiva.csv"),
        metadata=str(tmp / "comp_meta.json"),
    )
    _run(
        "14_compare_strategies.py",
        input=types.SimpleNamespace(
            points=str(labelled),
            thresholds=str(thresholds),
            disagreement=str(disagreement),
        ),
        output=compared,
        params=_Params(
            sampling={
                "indices": ["dnbr", "rdnbr"],
                "comparaciones": [
                    ["regional", "internacional"],
                    ["regional", "ad_hoc"],
                ],
                "anchos_sensibilidad_px": [0, 2],
            },
            criteria={"margen_equivalencia": 0.05, "nivel_ic": 0.95},
            comparison={
                "alfa_unilateral_familia": 0.025,
                "pares_descriptivos": [["internacional", "ad_hoc"]],
            },
            strategies={
                "internacional": ["internacional", "cortes_publicados"],
                "regional": ["regional", "otsu_multinivel"],
                "ad_hoc": ["adhoc", "otsu_multinivel"],
            },
            main_width=1,
            all_indices=["dnbr", "rdnbr"],
        ),
        log=log,
    )
    return {
        "decisions": pd.read_csv(compared.decisions),
        "mcnemar": pd.read_csv(compared.mcnemar),
        "descriptive": pd.read_csv(compared.descriptive),
        "points": pd.read_csv(labelled),
        "metrics": pd.read_csv(out.metrics, dtype={"aoi": str}),
        "matrices": pd.read_csv(out.matrices),
        "metadata": json.loads(Path(out.metadata).read_text()),
    }


def _value(outputs, index, strategy, metric, cls="ambas", width=1, method=None):
    m = outputs["metrics"]
    sel = (
        (m.indice == index)
        & (m.estrategia == strategy)
        & (m.metrica == metric)
        & (m.clase == cls)
        & (m.ancho_borde_px == width)
        & (m.aoi == "todas")
        & (m.uso == "todos")
    )
    if method:
        sel &= m.metodo == method
    else:
        sel &= m.grupo == "principal"
    assert sel.sum() == 1
    return m[sel].iloc[0]


def test_labels_match_known_reference(outputs):
    p = outputs["points"]
    assert len(p) == 720
    assert (p.referencia == p.columna.between(40, 99).astype(int)).all()


def test_perfect_map_has_accuracy_one_at_every_width(outputs):
    for width in (0, 1, 2):
        row = _value(outputs, "rdnbr", "regional", "exactitud_global", width=width)
        assert row.valor == pytest.approx(1.0)


def test_known_commission_error_is_recovered(outputs):
    # interior de 1 px: columnas sin las de borde (39-40 y 99-100)
    # no quemado: 39 + 59 = 98 columnas; el mapa ancho se equivoca en 101-119 (19)
    # quemado: columnas 41-98 (58); total 156
    row = _value(outputs, "dnbr", "internacional", "exactitud_global")
    assert row.valor == pytest.approx(1 - 19 / 156, abs=3 * row.ee)
    users = _value(outputs, "dnbr", "internacional", "exactitud_usuario", "quemado")
    assert users.valor == pytest.approx(58 / 77, abs=3 * users.ee)
    producers = _value(
        outputs, "dnbr", "internacional", "exactitud_productor", "quemado"
    )
    assert producers.valor == 1.0
    assert row.ic_inf <= row.valor <= row.ic_sup


def test_map_with_gaps_reports_coverage(outputs):
    cover = _value(outputs, "bai", "regional", "cobertura_mapa", method="kde_minimo")
    assert cover.valor == pytest.approx(0.5, abs=0.06)
    assert cover.grupo == "descriptivo_bai_mirbi"


def test_matrix_proportions_sum_to_one_and_metadata(outputs):
    g = outputs["matrices"].groupby(
        ["indice", "estrategia", "metodo", "ancho_borde_px", "aoi", "uso"]
    )
    assert np.allclose(g.proporcion_area.sum(), 1.0)
    assert outputs["metadata"]["puntos"] == 720


def test_accuracy_is_broken_down_by_land_use(outputs):
    # un solo uso en los datos sintéticos: su desglose iguala al total
    m = outputs["metrics"]
    assert set(m.uso) == {"todos", "forestal"}
    keys = ["indice", "estrategia", "metodo", "ancho_borde_px", "aoi"]
    keys += ["metrica", "clase"]
    total = m[m.uso == "todos"].set_index(keys).sort_index()
    by_use = m[m.uso == "forestal"].set_index(keys).sort_index()
    pd.testing.assert_frame_equal(
        total[["valor", "ee", "n"]], by_use[["valor", "ee", "n"]]
    )


def test_decisions_follow_known_differences(outputs):
    d = outputs["decisions"].set_index(["indice", "comparacion"])
    # dNBR: la regional copia la referencia y la internacional se equivoca
    row = d.loc["dnbr", "regional_vs_internacional"]
    assert row.diferencia == pytest.approx(19 / 156, abs=3 * row.ee)
    assert row.decision == "demostrada"
    # mapas idénticos (EE = 0): no evaluable, no se demuestra nada
    same = d.loc["dnbr", "regional_vs_ad_hoc"]
    assert same.diferencia == 0 and same.ee == 0
    assert same.decision == "no_demostrada" and np.isnan(same.p)
    assert len(d) == 4


def test_mcnemar_is_informative_for_three_pairs(outputs):
    mc = outputs["mcnemar"]
    assert len(mc) == 6  # tres pares en dos índices
    assert mc.advertencia.str.contains("no sustenta las decisiones").all()
    row = mc[(mc.indice == "dnbr") & (mc.b_estrategia == "internacional")].iloc[0]
    assert row.b > 0 and row.c == 0


def test_descriptive_tables_have_no_decision(outputs):
    desc = outputs["descriptive"]
    assert "decision" not in desc.columns
    assert {"ancho_borde", "por_aoi", "por_uso", "par_descriptivo"} <= set(
        desc.analisis
    )
