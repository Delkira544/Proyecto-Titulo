"""Sorteo de la muestra de validación (ADR-0028). No lee mapas ni referencia."""

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import xy

from burnsev.exports import check_alignment
from burnsev.runlog import setup_logging
from burnsev.sampling import DOMAIN_NAMES, EDGE, INTERIOR, draw_stratum

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))


def sha256(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
    return done.stdout.strip()


allocation = pd.read_csv(snakemake.input.allocation, dtype={"aoi": str})
rasters = {}
for domain_path, labels_path in zip(
    snakemake.input.domains, snakemake.input.labels, strict=True
):
    fire_id = next(
        part for part in domain_path.split("_") if part.startswith("emsr2026-")
    )
    with rasterio.open(domain_path) as dom, rasterio.open(labels_path) as lab:
        check_alignment(
            {
                "crs": str(dom.crs),
                "transform": tuple(dom.transform)[:6],
                "shape": dom.shape,
            },
            {
                "crs": str(lab.crs),
                "transform": tuple(lab.transform)[:6],
                "shape": lab.shape,
            },
        )
        strata = dict(zip(lab.descriptions, lab.read(), strict=True))["estrato"]
        rasters[fire_id] = (dom.read(1), strata, dom.transform, str(dom.crs))

frames = []
for row in allocation.sort_values(["aoi", "uso"]).to_dict("records"):
    domain, strata, transform, crs = rasters[row["fire_id"]]
    code = params.strata_codes[row["uso"]]
    for value, size, n in (
        (INTERIOR, row["N"], row["n"]),
        (EDGE, row["N_borde"], row["n_borde"]),
    ):
        mask = (domain == value) & (strata == code)
        if int(mask.sum()) != size:
            raise ValueError(
                f"{row['fire_id']} {row['uso']}: {int(mask.sum())} píxeles != {size}"
            )
        name = DOMAIN_NAMES[value]
        rows, cols = draw_stratum(
            mask, int(n), params.seed, params.seed_key, row["aoi"], row["uso"], name
        )
        xs, ys = xy(transform, rows, cols, offset="center")
        frames.append(
            pd.DataFrame(
                {
                    "fire_id": row["fire_id"],
                    "aoi": row["aoi"],
                    "uso": row["uso"],
                    "dominio": name,
                    "fila": rows,
                    "columna": cols,
                    "x": np.asarray(xs),
                    "y": np.asarray(ys),
                    "crs": crs,
                    "N_h": int(size),
                    "n_h": int(n),
                }
            )
        )
points = pd.concat(frames, ignore_index=True)
points.insert(0, "punto_id", [f"mv{i:05d}" for i in range(1, len(points) + 1)])
if points.duplicated(["fire_id", "fila", "columna"]).any():
    raise ValueError("Hay puntos repetidos")
points.to_csv(snakemake.output.points, index=False)

metadata = {
    "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
    "semilla": params.seed,
    "clave_semilla": params.seed_key,
    "numpy": np.__version__,
    "git_commit": git("rev-parse", "HEAD"),
    "git_con_cambios_sin_commit": bool(git("status", "--porcelain")),
    "puntos": len(points),
    "puntos_por_dominio": points["dominio"].value_counts().to_dict(),
    "sha256_muestra": sha256(snakemake.output.points),
    "sha256_insumos": {
        str(p): sha256(p)
        for p in [
            *snakemake.input.domains,
            *snakemake.input.labels,
            snakemake.input.allocation,
        ]
    },
}
Path(snakemake.output.metadata).write_text(
    json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
logger.info("Muestra: %d puntos; sha256=%s", len(points), metadata["sha256_muestra"])
