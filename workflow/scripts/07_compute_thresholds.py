"""Umbrales Otsu multinivel y mínimos KDE por combinación multimodal (HU-02.1)."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from burnsev.runlog import setup_logging
from burnsev.thresholds import (
    ESTADO_NO_ALCANZADO,
    build_threshold_tasks,
    run_threshold_task,
)

COLUMNAS = [
    "fire_id",
    "estrato",
    "indice",
    "metodo",
    "n_clases",
    "corte_k",
    "umbral",
    "estado",
    "n_pixeles",
    "n_muestra",
    "nbins",
    "kernel",
    "h_silverman",
    "h_usado",
    "factor_h",
]

# Con Python 3.14 el método de arranque por defecto es 'forkserver': cada proceso hijo
# vuelve a importar este archivo, donde no existe `snakemake`. El cuerpo va protegido.
if __name__ == "__main__":
    params = snakemake.params
    logger = setup_logging(snakemake.log[0], dict(params))
    umb = params.umbrales
    kde = umb["kde"]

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
    tasks, skipped = build_threshold_tasks(
        pixels,
        decisions,
        zone=params.zone,
        min_pixels=params.min_pixels,
        base_seed=params.seed,
        kwargs=kwargs,
    )
    logger.info(
        "Combinaciones multimodales: %d tareas (kernel gaussiano, n_clases=%d), "
        "%d omitidas por tener menos de %d píxeles, %d procesos",
        len(tasks),
        umb["n_clases"],
        len(skipped),
        params.min_pixels,
        snakemake.threads,
    )
    for omit in skipped:
        logger.warning("Omitida por píxeles insuficientes: %s", omit)

    with ProcessPoolExecutor(max_workers=snakemake.threads) as pool:
        rows = [row for group in pool.map(run_threshold_task, tasks) for row in group]
    result = pd.DataFrame(rows, columns=COLUMNAS)

    no_alcanzado = result.loc[
        result["estado"] == ESTADO_NO_ALCANZADO,
        ["fire_id", "estrato", "indice"],
    ].drop_duplicates()
    if len(no_alcanzado):
        logger.warning(
            "KDE sin los %d mínimos esperados en %d combinaciones:\n%s",
            umb["n_clases"] - 1,
            len(no_alcanzado),
            no_alcanzado.to_string(index=False),
        )
    result.to_csv(snakemake.output.thresholds, index=False)

    # Tabla de concordancia entre métodos (pendiente del ADR-0006): un pivote por corte.
    wide = result.pivot_table(
        index=["fire_id", "estrato", "indice", "corte_k"],
        columns="metodo",
        values="umbral",
        aggfunc="first",
    ).reset_index()
    wide = wide.rename(
        columns={"otsu_multinivel": "umbral_otsu", "kde_minimo": "umbral_kde"}
    )
    wide["diferencia_abs"] = np.abs(wide["umbral_otsu"] - wide["umbral_kde"])
    wide.to_csv(snakemake.output.comparison, index=False)
    logger.info(
        "Diferencia absoluta entre métodos: mediana %.4f, máximo %.4f (%d cortes)",
        wide["diferencia_abs"].median(),
        wide["diferencia_abs"].max(),
        len(wide),
    )
