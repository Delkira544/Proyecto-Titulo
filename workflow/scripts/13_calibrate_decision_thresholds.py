"""Umbrales de decisión calibrados con los mapas (ADR-0016). No lee la referencia."""

import numpy as np
import pandas as pd
import rasterio

from burnsev.decision import (
    EQUIVALENCE,
    SUPERIORITY,
    calibrate_thresholds,
    holm_levels,
)
from burnsev.multimodality import seed_for
from burnsev.runlog import setup_logging
from burnsev.sampling import INTERIOR

BURNED_FROM = 2  # clases 2 a 4 = quemado (ADR-0014)
KIND = {"internacional": SUPERIORITY, "ad_hoc": EQUIVALENCE}  # frente a la regional
params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
cfg, crit, cmp = params.sampling, params.criteria, params.comparison
allocation = pd.read_csv(snakemake.input.allocation, dtype={"aoi": str})


def band(index: str, strategy: str) -> str:
    source, method = params.strategies[strategy]
    return f"{index}__{source}__{method}"


rasters = {}
for domain_path, severity_path, labels_path in zip(
    snakemake.input.domains,
    snakemake.input.severity,
    snakemake.input.labels,
    strict=True,
):
    fire_id = next(
        part for part in domain_path.split("_") if part.startswith("emsr2026-")
    )
    with (
        rasterio.open(domain_path) as dom,
        rasterio.open(severity_path) as sev,
        rasterio.open(labels_path) as lab,
    ):
        rasters[fire_id] = (
            dom.read(1),
            dict(zip(sev.descriptions, sev.read(), strict=True)),
            dict(zip(lab.descriptions, lab.read(), strict=True))["estrato"],
        )

pairs = [(i, a, b) for i in cfg["indices"] for a, b in cfg["comparaciones"]]
disagreement = {key: [] for key in pairs}
for row in allocation.to_dict("records"):
    domain, bands, strata = rasters[row["fire_id"]]
    mask = (domain == INTERIOR) & (strata == params.strata_codes[row["uso"]])
    if int(mask.sum()) != row["N"]:
        raise ValueError(f"{row['fire_id']} {row['uso']}: tamaño no coincide")
    for index, a, b in pairs:
        x, y = bands[band(index, a)][mask], bands[band(index, b)][mask]
        disagreement[(index, a, b)].append(
            float(((x >= BURNED_FROM) != (y >= BURNED_FROM)).mean())
        )

population = allocation["N"].to_numpy(float)
weights = population / population.sum()
n = allocation["n"].to_numpy()
family = len(pairs)
alpha = cmp["alfa_unilateral_familia"]
levels = holm_levels(alpha, family)
calibration = cmp["calibracion"]
rows = []
for index, a, b in pairs:
    kind = KIND[b]
    result = calibrate_thresholds(
        kind,
        weights,
        np.array(disagreement[(index, a, b)]),
        n,
        population,
        levels,
        delta=crit["margen_equivalencia"],
        reps_screen=calibration["replicas_cribado"],
        reps_refine=calibration["replicas_refinamiento"],
        keep=calibration["repartos_a_refinar"],
        seed=seed_for(params.seed, "calibracion", index, b),
    )
    for step, item in enumerate(result, start=1):
        rows.append(
            {
                "indice": index,
                "comparacion": f"{a}_vs_{b}",
                "tipo": kind,
                "paso_holm": step,
                **item,
            }
        )
    logger.info("%s %s vs %s listo (%s)", index, a, b, kind)
table = pd.DataFrame(rows)
logger.info("Umbrales:\n%s", table.to_string(index=False))
table.to_csv(snakemake.output[0], index=False)
