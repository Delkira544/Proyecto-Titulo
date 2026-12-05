"""Umbrales ad hoc: Otsu y KDE sobre el propio evento de validación (HU-03.2)."""

from concurrent.futures import ProcessPoolExecutor

import pandas as pd
import rasterio

from burnsev.exports import check_alignment
from burnsev.pixel_stats import extract_pixels
from burnsev.runlog import setup_logging
from burnsev.severity import build_adhoc_tasks
from burnsev.thresholds import ESTADO_NO_ALCANZADO, run_threshold_task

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

# Python 3.14 usa 'forkserver': los hijos reimportan este archivo, sin `snakemake`.
if __name__ == "__main__":
    params = snakemake.params
    logger = setup_logging(snakemake.log[0], dict(params))
    umb = params.umbrales
    kde = umb["kde"]
    names = {code: name for name, code in params.strata_codes.items()}

    tables = []
    for fire_id, idx_path, lab_path in zip(
        params.fire_ids,
        snakemake.input.indices,
        snakemake.input.labels,
        strict=True,
    ):
        with rasterio.open(idx_path) as idx, rasterio.open(lab_path) as lab:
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
            tables.append(
                extract_pixels(
                    idx.read(),
                    lab.read(),
                    list(idx.descriptions),
                    list(lab.descriptions),
                    names,
                    params.nodata,
                    fire_id,
                )
            )
    pixels = pd.concat(tables, ignore_index=True)

    kwargs = {
        "n_classes": umb["n_clases"],
        "nbins": umb["otsu_nbins"],
        "clip_pct": params.clip_pct,
        "n_sample": kde["n_muestra"],
        "factor_range": kde["factor_h"],
        "n_factors": kde["n_factores"],
        "n_points": kde["puntos_rejilla"],
    }
    tasks, skipped = build_adhoc_tasks(
        pixels,
        params.index_names,
        zone=params.zone,
        min_pixels=params.min_pixels,
        base_seed=params.seed,
        kwargs=kwargs,
    )
    logger.info(
        "Ad hoc: %d tareas (n_clases=%d, semilla base %d), %d omitidas, %d procesos",
        len(tasks),
        umb["n_clases"],
        params.seed,
        len(skipped),
        snakemake.threads,
    )
    for omit in skipped:
        logger.warning("Omitida por píxeles insuficientes: %s", omit)

    with ProcessPoolExecutor(max_workers=snakemake.threads) as pool:
        rows = [row for group in pool.map(run_threshold_task, tasks) for row in group]
    result = pd.DataFrame(rows, columns=COLUMNAS)
    bad = result.loc[
        result["estado"] == ESTADO_NO_ALCANZADO, ["fire_id", "estrato", "indice"]
    ].drop_duplicates()
    if len(bad):
        logger.warning("KDE sin los mínimos esperados:\n%s", bad.to_string(index=False))
    result.to_csv(snakemake.output.thresholds, index=False)
