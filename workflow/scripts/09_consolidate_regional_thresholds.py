"""Umbral regional por mediana, IQR y CV, con marca estable/inestable (HU-02.2)."""

import pandas as pd

from burnsev.regional import (
    ESTADO_ESTABLE,
    ESTADO_INESTABLE,
    ESTADO_INSUFICIENTE,
    aggregate_combination,
    summarize_thresholds,
)
from burnsev.runlog import setup_logging

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))

thresholds = pd.read_csv(snakemake.input.thresholds)
fires = pd.read_csv(snakemake.input.fires, sep="\t")
bad = set(thresholds["fire_id"].astype(str)) - set(
    fires.loc[fires["role"] == params.role, "fire_id"]
)
if bad:
    raise ValueError(f"Incendios que no son de rol {params.role}: {sorted(bad)}")

per_cut = summarize_thresholds(
    thresholds, min_fires=params.min_fires, cv_max=params.cv_max
)
combination = aggregate_combination(per_cut)
per_cut.to_csv(snakemake.output.per_cut, index=False)
combination.to_csv(snakemake.output.combination, index=False)

counts = combination["estado"].value_counts()
logger.info(
    "Combinaciones índice-estrato-método: %d (%s: %d, %s: %d, %s: %d); "
    "CV máximo %.2f, mínimo de incendios %d",
    len(combination),
    ESTADO_ESTABLE,
    counts.get(ESTADO_ESTABLE, 0),
    ESTADO_INESTABLE,
    counts.get(ESTADO_INESTABLE, 0),
    ESTADO_INSUFICIENTE,
    counts.get(ESTADO_INSUFICIENTE, 0),
    params.cv_max,
    params.min_fires,
)
