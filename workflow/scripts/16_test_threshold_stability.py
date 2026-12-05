"""Estabilidad de los umbrales regionales ante la semilla y los datos (ADR-0030).

Repite la etapa 07 (mismas combinaciones, recorte y parámetros) y mide cuánto se
mueve el umbral regional. No modifica ningún umbral ni mapa.
"""

import hashlib
import json
import subprocess
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from burnsev.multimodality import seed_for
from burnsev.runlog import setup_logging
from burnsev.stability import (
    regional_median,
    relative_change,
    subsample_fraction,
    summarize_change,
)
from burnsev.thresholds import build_threshold_tasks, run_threshold_task

# Con Python 3.14 el método de arranque es 'forkserver': los procesos hijo vuelven a
# importar este archivo, donde no existe `snakemake`. El cuerpo va protegido.
if __name__ == "__main__":
    params = snakemake.params
    logger = setup_logging(snakemake.log[0], dict(params))
    umb, kde, cfg = params.umbrales, params.umbrales["kde"], params.stability
    base_seed = params.seed

    pixels = pd.read_parquet(snakemake.input.pixels)
    decisions = pd.read_csv(snakemake.input.decisions)
    fires = pd.read_csv(snakemake.input.fires, sep="\t")
    bad = set(pixels["fire_id"].astype(str)) - set(
        fires.loc[fires["role"] == params.role, "fire_id"]
    )
    if bad:
        raise ValueError(f"Incendios que no son de rol {params.role}: {sorted(bad)}")

    kwargs = {
        "n_classes": umb["n_clases"],
        "nbins": umb["otsu_nbins"],
        "clip_pct": params.clip_pct,
        "n_sample": kde["n_muestra"],
        "factor_range": kde["factor_h"],
        "n_factors": kde["n_factores"],
        "n_points": kde["puntos_rejilla"],
    }

    def build(seed: int) -> list[dict]:
        tasks, _ = build_threshold_tasks(
            pixels,
            decisions,
            zone=params.zone,
            min_pixels=params.min_pixels,
            base_seed=seed,
            kwargs=kwargs,
        )
        return tasks

    seed_regional, data_regional = [], []
    with ProcessPoolExecutor(max_workers=snakemake.threads) as pool:
        for i in range(cfg["repeticiones_semilla"]):
            tasks = build(base_seed + i)
            rows = [r for g in pool.map(run_threshold_task, tasks) for r in g]
            table = pd.DataFrame(rows)
            kde_rows = table[table["metodo"] == "kde_minimo"]
            seed_regional.append(regional_median(pd.DataFrame(kde_rows)))
            logger.info("Semilla %d de %d", i + 1, cfg["repeticiones_semilla"])
        for rep in range(cfg["repeticiones_datos"]):
            tasks = build(base_seed)
            for task in tasks:
                task["values"] = subsample_fraction(
                    task["values"],
                    cfg["fraccion_datos"],
                    seed_for(
                        base_seed, cfg["clave_semilla"], rep, *task["key"].values()
                    ),
                )
            rows = [r for g in pool.map(run_threshold_task, tasks) for r in g]
            data_regional.append(regional_median(pd.DataFrame(rows)))
            logger.info("Datos %d de %d", rep + 1, cfg["repeticiones_datos"])

    by_seed = relative_change(seed_regional)
    by_data = relative_change(data_regional)
    # control: la repetición 0 de la semilla reproduce el umbral regional del flujo
    flow = pd.read_csv(snakemake.input.regional)
    flow = flow[flow["metodo"] == "kde_minimo"]
    control = seed_regional[0].merge(
        flow[["estrato", "indice", "metodo", "corte_k", "mediana"]],
        on=["estrato", "indice", "metodo", "corte_k"],
        suffixes=("", "_flujo"),
    )
    control = control.dropna(subset=["mediana", "mediana_flujo"])
    gap = float((control["mediana"] - control["mediana_flujo"]).abs().max())
    logger.info(
        "Control semilla 0 frente al flujo: %d cortes, diferencia máxima %.3g",
        len(control),
        gap,
    )
    if not np.isclose(gap, 0.0, atol=1e-9):
        raise ValueError(f"La semilla 0 no reproduce el flujo (diferencia {gap})")

    summary = pd.concat(
        [
            summarize_change(
                by_seed.assign(prueba="semilla"),
                limit=cfg["cambio_maximo"],
                main_strata=cfg["estratos_principales"],
            ).assign(prueba="semilla"),
            summarize_change(
                by_data.assign(prueba="datos"),
                limit=cfg["cambio_maximo"],
                main_strata=cfg["estratos_principales"],
            ).assign(prueba="datos"),
        ],
        ignore_index=True,
    )
    out = snakemake.output
    by_seed.to_csv(out.seed, index=False)
    by_data.to_csv(out.data, index=False)
    summary.to_csv(out.summary, index=False)

    def sha256(path: str) -> str:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    def git(*args: str) -> str:
        done = subprocess.run(
            ["git", *args], capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    metadata = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "git_commit": git("rev-parse", "HEAD"),
        "git_con_cambios_sin_commit": bool(git("status", "--porcelain")),
        "numpy": np.__version__,
        "control_semilla_0_diferencia_max": gap,
        "sha256": {
            str(p): sha256(p)
            for p in [
                snakemake.input.pixels,
                snakemake.input.decisions,
                out.seed,
                out.data,
                out.summary,
            ]
        },
    }
    Path(out.metadata).write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    logger.info("Estabilidad escrita: %d filas de resumen", len(summary))
