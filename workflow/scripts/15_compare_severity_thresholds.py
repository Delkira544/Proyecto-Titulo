"""Diferencias entre los cortes de las tres estrategias (ADR-0029)."""

import pandas as pd

from burnsev.disagreement import threshold_differences
from burnsev.runlog import setup_logging
from burnsev.severity import rdnbr_cuts_to_project_scale, validate_cuts

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
n_cuts = params.n_classes - 1
intl = params.international
international = {
    "dnbr": validate_cuts(intl["dnbr"], n_cuts),
    "rdnbr": validate_cuts(rdnbr_cuts_to_project_scale(intl["rdnbr_x1000"]), n_cuts),
}
table = threshold_differences(
    pd.read_csv(snakemake.input.adhoc),
    pd.read_csv(snakemake.input.regional),
    pd.read_csv(snakemake.input.loo),
    international,
)
table.to_csv(snakemake.output[0], index=False)
logger.info("Cortes comparados: %d filas", len(table))
