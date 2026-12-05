"""Contraste del corte 1 con la zona no quemada de los incendios de calibración."""

import pandas as pd

from burnsev.runlog import setup_logging
from burnsev.severity import rdnbr_cuts_to_project_scale
from burnsev.unburned import contrast_first_cut, unburned_stats

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))

pixels = pd.read_parquet(snakemake.input.pixels)
fires = pd.read_csv(snakemake.input.fires, sep="\t")
bad = set(pixels["fire_id"].astype(str)) - set(
    fires.loc[fires["role"] == params.role, "fire_id"]
)
if bad:
    raise ValueError(f"Incendios que no son de rol {params.role}: {sorted(bad)}")

stats = unburned_stats(
    pixels,
    params.index_names,
    zone=params.zone,
    n_sd=params.n_sd,
    min_pixels=params.min_pixels,
)
if stats.empty:
    raise ValueError(f"Sin grupos con {params.min_pixels} píxeles en '{params.zone}'")
international = {
    "dnbr": params.international["dnbr"][0],
    "rdnbr": rdnbr_cuts_to_project_scale(params.international["rdnbr_x1000"])[0],
}
summary = contrast_first_cut(
    stats,
    pd.read_csv(snakemake.input.per_fire),
    pd.read_csv(snakemake.input.regional),
    international,
    recommended_pixels=params.recommended_pixels,
)
stats.to_csv(snakemake.output.per_fire, index=False)
summary.to_csv(snakemake.output.summary, index=False)
logger.info(
    "Contraste: %d combinaciones incendio-estrato-índice, %d con menos de %d píxeles",
    len(stats),
    int((stats["n_pixeles"] < params.recommended_pixels).sum()),
    params.recommended_pixels,
)
