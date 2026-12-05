"""Mapas de la zona de estudio y de los incendios de calibración (CRS del proyecto)."""

import geopandas as gpd
import matplotlib
import pandas as pd
from shapely.geometry import box

from burnsev.runlog import setup_logging

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))


def load(path: str) -> gpd.GeoDataFrame:
    """Lee una capa, exige CRS declarado y la reproyecta al CRS del proyecto."""
    layer = gpd.read_file(path)
    if layer.crs is None:
        raise ValueError(f"Capa sin CRS declarado: {path}")
    return layer.to_crs(params.crs)


def region_only(layer: gpd.GeoDataFrame, region: gpd.GeoDataFrame):
    """Elementos cuyo punto interior cae dentro de la región."""
    return layer[layer.representative_point().within(region.union_all())]


regions = load(snakemake.input.regions)
biobio = gpd.GeoDataFrame(
    regions[regions[params.region_column].astype(int) == params.region_code]
)
if biobio.empty:
    raise ValueError("No se encontró la región del Biobío en la capa regional")
communes = region_only(load(snakemake.input.communes), biobio)
provinces = region_only(load(snakemake.input.provinces), biobio)
logger.info("%d comunas y %d provincias", len(communes), len(provinces))

STYLE = [
    ("Límites comunales", "#9a9a9a", 0.4),
    ("Límites provinciales", "#555555", 0.9),
    ("Límites regionales", "#000000", 1.6),
]


def base(ax) -> None:
    for layer, (_, color, width) in zip(
        (communes, provinces, biobio), STYLE, strict=True
    ):
        layer.boundary.plot(ax=ax, color=color, linewidth=width)
    ax.set_aspect("equal")
    ax.ticklabel_format(style="plain", useOffset=False)
    ax.tick_params(labelsize=7)
    ax.grid(linewidth=0.3, alpha=0.5)
    ax.set_xlabel(f"Este (m), {params.crs}", fontsize=8)
    ax.set_ylabel("Norte (m)", fontsize=8)
    ax.annotate(
        "N",
        xy=(0.05, 0.96),
        xytext=(0.05, 0.86),
        xycoords="axes fraction",
        ha="center",
        arrowprops={"arrowstyle": "-|>", "color": "black"},
    )


handles = [Line2D([], [], color=c, linewidth=w, label=n) for n, c, w in STYLE]

fig, (ax, inset) = plt.subplots(1, 2, figsize=(8.5, 5.6), width_ratios=[4, 1])
base(ax)
ax.legend(handles=handles, title="Simbología", loc="lower right", fontsize=7)
continent = gpd.GeoSeries([box(*params.continental_box)], crs="EPSG:4326")
country = regions.simplify(params.simplify_m).clip(continent.to_crs(params.crs))
country.boundary.plot(ax=inset, color="black", linewidth=0.4)
biobio.plot(ax=inset, color="#d73027")
inset.set_aspect("equal")
inset.set_axis_off()
inset.set_title("Chile continental", fontsize=8)
fig.tight_layout()
fig.savefig(snakemake.output.zone)
plt.close(fig)


def season_fires(path: str) -> gpd.GeoDataFrame:
    """Perímetros del Biobío de una temporada (geometrías sin reparar: solo dibujo)."""
    layer = load(path)
    column = next(c for c in layer.columns if c.upper() == "CODREG")
    matches = pd.to_numeric(layer[column], errors="coerce") == params.region_code
    return gpd.GeoDataFrame(layer[matches])


fig, ax = plt.subplots(figsize=(8.5, 5.4))
base(ax)
season_handles = []
for season, path, color in zip(
    params.seasons, snakemake.input.fires, params.colors, strict=True
):
    part = season_fires(path)
    logger.info("Temporada %s: %d perímetros del Biobío", season, len(part))
    part.plot(ax=ax, facecolor=color, edgecolor="#333333", linewidth=0.2)
    label = f"Incendios {season.replace('_', '-')}"
    season_handles.append(Patch(color=color, label=label))
ax.legend(
    handles=handles + season_handles,
    title="Simbología",
    loc="center left",
    bbox_to_anchor=(1.02, 0.5),
    fontsize=7,
)
fig.tight_layout()
fig.savefig(snakemake.output.fires)
plt.close(fig)

MONTHS = "Jul Ago Sep Oct Nov Dic Ene Feb Mar Abr May Jun".split()
fig, ax = plt.subplots(figsize=(8.0, 3.2))
bars = ax.bar(MONTHS, params.monthly, color="#d6604d")
ax.bar_label(
    bars, labels=[f"{v:.1f}".replace(".", ",") for v in params.monthly], fontsize=7
)
ax.set_ylabel("Incendios (%)")
ax.spines[["top", "right"]].set_visible(False)
ax.margins(y=0.12)
fig.tight_layout()
fig.savefig(snakemake.output.monthly)
plt.close(fig)
