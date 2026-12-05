"""Clasifica una AOI del evento con las estrategias internacional, regional y ad hoc."""

from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from burnsev.exports import check_alignment
from burnsev.runlog import setup_logging
from burnsev.severity import (
    CLASES,
    SIN_DATO,
    adhoc_cuts,
    classify_stratified,
    rdnbr_cuts_to_project_scale,
    regional_cuts,
    validate_cuts,
)

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
fire_id = snakemake.wildcards.fire_id
n_cuts = params.n_classes - 1
codes: dict[str, int] = dict(params.strata_codes)

with (
    rasterio.open(snakemake.input.indices) as idx,
    rasterio.open(snakemake.input.labels) as lab,
):
    check_alignment(
        {
            "crs": str(idx.crs),
            "transform": tuple(idx.transform)[:6],
            "shape": idx.shape,
        },
        {
            "crs": str(lab.crs),
            "transform": tuple(lab.transform)[:6],
            "shape": lab.shape,
        },
    )
    if idx.nodata != params.nodata:
        raise ValueError(f"{fire_id}: nodata {idx.nodata} != {params.nodata}")
    data = dict(zip(idx.descriptions, idx.read(), strict=True))
    strata = dict(zip(lab.descriptions, lab.read(), strict=True))["estrato"]
    profile = idx.profile

regional = pd.read_csv(snakemake.input.regional)
adhoc = pd.read_csv(snakemake.input.adhoc)
intl = params.international
intl_cuts = {
    "dnbr": validate_cuts(intl["dnbr"], n_cuts),
    "rdnbr": validate_cuts(rdnbr_cuts_to_project_scale(intl["rdnbr_x1000"]), n_cuts),
}

# (índice, estrategia, método) -> mapa de cortes por código de estrato
plan: list[tuple[str, str, str, dict[int, list[float] | None]]] = []
for indice, cuts in intl_cuts.items():
    plan.append(
        (
            indice,
            "internacional",
            "cortes_publicados",
            dict.fromkeys(codes.values(), cuts),
        )
    )
for strategy in ("regional", "adhoc"):
    for indice in params.index_names:
        for method in params.methods:
            by_stratum: dict[int, list[float] | None] = {}
            for name, code in codes.items():
                if strategy == "regional":
                    cuts, why = regional_cuts(regional, indice, name, method, n_cuts)
                else:
                    cuts, why = adhoc_cuts(adhoc, fire_id, indice, name, method, n_cuts)
                if cuts is None:
                    logger.warning(
                        "%s %s %s %s: sin cortes (%s)",
                        strategy,
                        indice,
                        method,
                        name,
                        why,
                    )
                by_stratum[code] = cuts
            plan.append((indice, strategy, method, by_stratum))

bands, names, rows = [], [], []
for indice, strategy, method, by_stratum in plan:
    values = data[indice].astype(np.float32)
    valid = values != params.nodata
    values = np.where(valid, values, np.nan)
    out = classify_stratified(values, strata, by_stratum)
    bands.append(out)
    names.append(f"{indice}__{strategy}__{method}")
    base = {
        "fire_id": fire_id,
        "indice": indice,
        "estrategia": strategy,
        "metodo": method,
    }
    rows.append(
        {
            **base,
            **{f"clase_{n}": int((out == c).sum()) for n, c in CLASES.items()},
            "sin_dato_indice": int((~valid).sum()),
            "sin_dato_catastro": int((valid & (strata == 0)).sum()),
            "sin_dato_umbral": int((valid & (strata != 0) & (out == SIN_DATO)).sum()),
        }
    )

profile.update(
    count=len(bands),
    dtype="uint8",
    nodata=SIN_DATO,
    compress="deflate",
    tiled=True,
    blockxsize=256,
    blockysize=256,
)
Path(snakemake.output.raster).parent.mkdir(parents=True, exist_ok=True)
with rasterio.open(snakemake.output.raster, "w", **profile) as dst:
    for i, (name, band) in enumerate(zip(names, bands, strict=True), start=1):
        dst.write(band, i)
        dst.set_band_description(i, name)
    dst.update_tags(clases=str(dict(params.classes)))
pd.DataFrame(rows).to_csv(snakemake.output.counts, index=False)
logger.info("%s: %d bandas escritas", fire_id, len(bands))
