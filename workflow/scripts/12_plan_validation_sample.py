"""Tamaño y reparto de la muestra desde las proporciones de los mapas (ADR-0028).

No lee la geometría de referencia: usa los dominios ya construidos.
"""

import numpy as np
import pandas as pd
import rasterio

from burnsev.exports import check_alignment
from burnsev.multimodality import seed_for
from burnsev.runlog import setup_logging
from burnsev.sampling import (
    EDGE,
    INTERIOR,
    edge_allocation,
    plan_interior_allocation,
    simulate_equivalence_power,
)

BURNED_FROM = 2  # clases 2 a 4 = quemado (clasificacion.clases, ADR-0014)
params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
cfg, crit = params.sampling, params.criteria
strategies = dict(params.strategies)


def band_name(index: str, strategy: str) -> str:
    source, method = strategies[strategy]
    return f"{index}__{source}__{method}"


maps = [band_name(i, s) for i in cfg["indices"] for s in strategies]
pairs = {
    f"{i}: {a} vs {b}": (band_name(i, a), band_name(i, b))
    for i in cfg["indices"]
    for a, b in cfg["comparaciones"]
}

rows = []
inputs = zip(
    snakemake.input.domains,
    snakemake.input.severity,
    snakemake.input.labels,
    strict=True,
)
for domain_path, severity_path, labels_path in inputs:
    with (
        rasterio.open(domain_path) as dom,
        rasterio.open(severity_path) as sev,
        rasterio.open(labels_path) as lab,
    ):
        grids = [
            {"crs": str(r.crs), "transform": tuple(r.transform)[:6], "shape": r.shape}
            for r in (dom, sev, lab)
        ]
        check_alignment(grids[0], grids[1])
        check_alignment(grids[0], grids[2])
        domain = dom.read(1)
        bands = dict(zip(sev.descriptions, sev.read(), strict=True))
        strata = dict(zip(lab.descriptions, lab.read(), strict=True))["estrato"]
    fire_id = next(
        part for part in domain_path.split("_") if part.startswith("emsr2026-")
    )
    for use, code in params.strata_codes.items():
        interior = (domain == INTERIOR) & (strata == code)
        edge = (domain == EDGE) & (strata == code)
        if not interior.any():
            continue
        row = {
            "fire_id": fire_id,
            "aoi": fire_id.split("-")[1],
            "uso": use,
            "N": int(interior.sum()),
            "N_borde": int(edge.sum()),
        }
        for name in maps:
            row[name] = float((bands[name][interior] >= BURNED_FROM).mean())
        for label, (x, y) in pairs.items():
            differ = (bands[x][interior] >= BURNED_FROM) != (
                bands[y][interior] >= BURNED_FROM
            )
            row[label] = float(differ.mean())
        rows.append(row)

alpha_side = (1 - crit["nivel_ic"]) / 2 / len(pairs)  # paso más exigente de Holm
table, info = plan_interior_allocation(
    pd.DataFrame(rows),
    map_columns=maps,
    pair_columns=list(pairs),
    minimum_class=cfg["minimo_por_clase"],
    n_sd=cfg["desviaciones_minimo"],
    minimum_stratum=cfg["minimo_por_estrato"],
    delta=crit["margen_equivalencia"],
    alpha_side=alpha_side,
    power=cfg["potencia"],
    assumed_diff=cfg["diferencia_supuesta"],
)
table["n_borde"] = edge_allocation(
    table["n"].to_numpy(), table["N"].to_numpy(), table["N_borde"].to_numpy()
)
logger.info("Mínimos C1 por AOI: %s", info["minimos_c1"])
logger.info("Base=%d factor=%.4f", info["n_base"], info["factor"])
logger.info("Interior=%d borde=%d", table["n"].sum(), table["n_borde"].sum())

weights = (table["N"] / table["N"].sum()).to_numpy()
power_rows = []
for label in pairs:
    psi = table[label].to_numpy()
    for true_diff in sorted({0.0, float(cfg["diferencia_supuesta"])}):
        if psi.min() < true_diff:
            logger.warning(
                "%s: en algún estrato psi < %.3f; allí se simula diferencia = psi",
                label,
                true_diff,
            )
        value = simulate_equivalence_power(
            weights,
            psi,
            table["n"].to_numpy(),
            true_diff=true_diff,
            delta=crit["margen_equivalencia"],
            alpha_side=alpha_side,
            reps=cfg["repeticiones_potencia"],
            seed=seed_for(params.seed, "potencia", label, str(true_diff)),
        )
        power_rows.append(
            {
                "comparacion": label,
                "discrepancia": float(np.sum(weights * psi)),
                "diferencia_real": true_diff,
                "potencia_simulada": value,
            }
        )
power = pd.DataFrame(power_rows)
logger.info("Potencia:\n%s", power.to_string(index=False))
low = power[power["potencia_simulada"] < cfg["potencia_simulada_minima"]]
if not low.empty:
    raise ValueError(f"Potencia bajo el mínimo:\n{low.to_string(index=False)}")

table[["fire_id", "aoi", "uso", "N", "n", "N_borde", "n_borde"]].to_csv(
    snakemake.output.allocation, index=False
)
power.to_csv(snakemake.output.pairs, index=False)
