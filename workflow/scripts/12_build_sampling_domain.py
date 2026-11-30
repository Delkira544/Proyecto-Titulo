"""Dominios de muestreo (interior / borde de la referencia) de una AOI.

La etiqueta de referencia solo se usa en memoria para ubicar el borde: no se
guarda ni se informa, y no se compara con ningún mapa.
"""

from pathlib import Path

import geopandas as gpd
import rasterio

from burnsev.exports import check_alignment
from burnsev.runlog import setup_logging
from burnsev.sampling import (
    EDGE,
    INTERIOR,
    common_frame,
    coverage_fraction,
    reference_border,
    sampling_domain,
)

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
fire_id = snakemake.wildcards.fire_id

with (
    rasterio.open(snakemake.input.severity) as sev,
    rasterio.open(snakemake.input.labels) as lab,
):
    check_alignment(
        {
            "crs": str(sev.crs),
            "transform": tuple(sev.transform)[:6],
            "shape": sev.shape,
        },
        {
            "crs": str(lab.crs),
            "transform": tuple(lab.transform)[:6],
            "shape": lab.shape,
        },
    )
    if sev.crs is None or sev.crs.to_string() != params.crs:
        raise ValueError(f"{fire_id}: CRS {sev.crs} != {params.crs}")
    bands = dict(zip(sev.descriptions, sev.read(), strict=True))
    labels = dict(zip(lab.descriptions, lab.read(), strict=True))
    transform, shape, profile = sev.transform, sev.shape, sev.profile

names = [
    f"{index}__{strategy}__{method}"
    for index in params.indices
    for strategy, method in params.strategies.values()
]
missing = [n for n in names if n not in bands]
if missing:
    raise KeyError(f"{fire_id}: faltan mapas {missing}")

reference = gpd.read_file(snakemake.input.reference)
if reference.crs is None:
    raise ValueError("La referencia no declara CRS")
selected = reference[reference["fire_id"] == fire_id]
if selected.empty or not selected.geometry.is_valid.all():
    raise ValueError(f"{fire_id}: referencia ausente o con geometría inválida")
geometry = selected.to_crs(params.crs).geometry.union_all()

zone = labels["zona"] == 1
burned = coverage_fraction(geometry, transform, shape, params.sub) > params.majority
border = reference_border(burned, zone, params.width_px)
frame = common_frame(
    {n: bands[n] for n in names},
    zone,
    labels["estrato"],
    list(params.strata_codes.values()),
)
domain = sampling_domain(frame, border)

profile.update(
    count=1,
    dtype="uint8",
    nodata=0,
    compress="deflate",
    tiled=True,
    blockxsize=256,
    blockysize=256,
)
Path(snakemake.output[0]).parent.mkdir(parents=True, exist_ok=True)
with rasterio.open(snakemake.output[0], "w", **profile) as dst:
    dst.write(domain, 1)
    dst.set_band_description(1, "dominio")
logger.info(
    "%s: zona=%d marco=%d interior=%d borde=%d (ancho %d px)",
    fire_id,
    int(zone.sum()),
    int(frame.sum()),
    int((domain == INTERIOR).sum()),
    int((domain == EDGE).sum()),
    params.width_px,
)
