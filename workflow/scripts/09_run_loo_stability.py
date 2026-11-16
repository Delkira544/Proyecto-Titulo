"""Validación dejando un incendio fuera sobre la mediana regional (HU-02.2)."""

import pandas as pd

from burnsev.regional import leave_one_out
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

iterations, summary = leave_one_out(thresholds, min_fires=params.min_fires)
iterations.to_csv(snakemake.output.iterations, index=False)
summary.to_csv(snakemake.output.summary, index=False)

logger.info(
    "LOO: %d unidades, %d iteraciones; desviación relativa máxima %.3f; "
    "iteraciones con el orden de cortes roto: %d",
    len(summary),
    len(iterations),
    summary["desv_rel_max"].max(),
    int(summary["iteraciones_orden_roto"].to_numpy().sum()),
)
