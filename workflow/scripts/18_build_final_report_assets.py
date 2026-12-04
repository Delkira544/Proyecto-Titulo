"""Tablas, mapas y figuras del informe final, desde las salidas del flujo."""

from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize

from burnsev import report_final as rf
from burnsev.runlog import setup_logging

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
inp = snakemake.input


def read(path: str, **kwargs) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"aoi": str}, **kwargs)


out_dir = Path(snakemake.output.tables)
out_dir.mkdir(parents=True, exist_ok=True)
scenes = pd.concat([pd.read_csv(p) for p in inp.scenes])
metrics = read(inp.metrics)
fragments = {
    "tab_incendios.tex": rf.table_fires(read(inp.fires)),
    "tab_estadisticos.tex": rf.table_index_statistics(read(inp.statistics)),
    "tab_multimodalidad.tex": rf.table_multimodality(read(inp.pool)),
    "tab_suficiencia.tex": rf.table_sufficiency(read(inp.sufficiency)),
    "tab_escenas.tex": rf.table_validation_scenes(read(inp.validation), scenes),
    "tab_referencia.tex": rf.table_reference_layers(
        pd.read_csv(inp.layers, sep="\t", dtype={"aoi": str})
    ),
    "tab_regional_todos.tex": rf.table_regional_all(read(inp.regional)),
    "tab_adhoc.tex": rf.table_adhoc(read(inp.adhoc)),
    "tab_contraste.tex": rf.table_unburned_contrast(read(inp.contrast)),
    "tab_exactitud_aoi.tex": rf.table_accuracy_by_aoi(metrics),
    "tab_exactitud_secundaria.tex": rf.table_accuracy_secondary(metrics),
    "tab_areas.tex": rf.table_class_areas(read(inp.areas)),
    "tab_desacuerdo_uso.tex": rf.table_disagreement_by_use(read(inp.disagreement)),
}
for name, text in fragments.items():
    (out_dir / name).write_text(text, encoding="utf-8")

# --- mapas del evento: referencia y las tres estrategias -------------------
CLASS_COLORS = ["#d9d9d9", "#1a9850", "#fee08b", "#fc8d59", "#a50026"]
cmap = ListedColormap(CLASS_COLORS)
reference = gpd.read_file(inp.reference)
severity = {Path(p).name.split("_")[1]: p for p in inp.severity}
labels = {Path(p).name.split("_")[1]: p for p in inp.labels}


def load(fire_id: str):
    with rasterio.open(severity[fire_id]) as src:
        bands = dict(zip(src.descriptions, src.read(), strict=True))
        transform, shape, crs = src.transform, src.shape, src.crs
    with rasterio.open(labels[fire_id]) as lab:
        zone = dict(zip(lab.descriptions, lab.read(), strict=True))["zona"] == 1
    geom = reference[reference["fire_id"] == fire_id].to_crs(crs).geometry
    burned = rasterize(
        [(g, 1) for g in geom], out_shape=shape, transform=transform, dtype="uint8"
    )
    return bands, zone, burned


def plot_event(index: str, label: str, path: str) -> None:
    fire_ids = sorted(severity)
    fig, axes = plt.subplots(len(fire_ids), 4, figsize=(9, 3.0 * len(fire_ids)))
    titles = ["Referencia EMSR859", "Internacional", "Regional", "Ad hoc"]
    names = [
        None,
        f"{index}__internacional__cortes_publicados",
        f"{index}__regional__otsu_multinivel",
        f"{index}__adhoc__otsu_multinivel",
    ]
    for row, fire_id in enumerate(fire_ids):
        bands, zone, burned = load(fire_id)
        rows_any, cols_any = np.where(zone)
        window = (
            slice(rows_any.min(), rows_any.max() + 1),
            slice(cols_any.min(), cols_any.max() + 1),
        )
        for col, name in enumerate(names):
            ax = axes[row][col]
            if name is None:
                image = np.where(burned == 1, 4, 1).astype(float)
            else:
                image = bands[name].astype(float)
            image[~zone] = np.nan
            ax.imshow(
                image[window], cmap=cmap, vmin=-0.5, vmax=4.5, interpolation="nearest"
            )
            ax.set_xticks([])
            ax.set_yticks([])
            if row == 0:
                ax.set_title(titles[col], fontsize=9)
            if col == 0:
                ax.set_ylabel(f"AOI{fire_id[-2:]}", fontsize=9)
    legend = [
        Patch(color=CLASS_COLORS[0], label="Sin dato"),
        Patch(color=CLASS_COLORS[1], label="Sin quemar"),
        Patch(color=CLASS_COLORS[2], label="Baja"),
        Patch(color=CLASS_COLORS[3], label="Moderada"),
        Patch(color=CLASS_COLORS[4], label="Alta (en la referencia: quemado)"),
    ]
    fig.legend(handles=legend, loc="lower center", ncol=5, fontsize=8, frameon=False)
    fig.suptitle(f"Clasificación del evento de enero de 2026 con {label}", fontsize=10)
    fig.tight_layout(rect=(0, 0.04, 1, 0.97))
    fig.savefig(path, dpi=params.dpi)
    plt.close(fig)


plot_event("dnbr", "dNBR", snakemake.output.map_dnbr)
plot_event("rdnbr", "RdNBR", snakemake.output.map_rdnbr)


def plot_areas(areas: pd.DataFrame, path: str) -> None:
    part = areas[
        (areas["aoi"] == "todas")
        & (areas["uso"] == "todos")
        & areas["metodo"].isin(["otsu_multinivel", "cortes_publicados"])
    ]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
    for ax, (index, label) in zip(
        axes, {"dnbr": "dNBR", "rdnbr": "RdNBR"}.items(), strict=True
    ):
        bottom = np.zeros(3)
        shares = []
        for strategy in ("internacional", "regional", "adhoc"):
            own = part[(part["indice"] == index) & (part["estrategia"] == strategy)]
            hectares = dict(zip(own["clase"], own["hectareas"], strict=True))
            values = np.array([hectares.get(k, 0.0) for k in (1, 2, 3, 4)])
            shares.append(100 * values / values.sum())
        shares = np.array(shares)
        for k, name in enumerate(["Sin quemar", "Baja", "Moderada", "Alta"]):
            ax.bar(
                range(3),
                shares[:, k],
                bottom=bottom,
                color=CLASS_COLORS[k + 1],
                label=name,
            )
            bottom += shares[:, k]
        ax.set_xticks(range(3))
        ax.set_xticklabels(["Internacional", "Regional", "Ad hoc"], fontsize=8)
        ax.set_title(label, fontsize=10)
    axes[0].set_ylabel("Superficie con clase (%)")
    axes[1].legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    fig.tight_layout()
    fig.savefig(path, dpi=params.dpi)
    plt.close(fig)


plot_areas(read(inp.areas), snakemake.output.area_figure)
logger.info("%d tablas y 3 figuras del informe final", len(fragments))
