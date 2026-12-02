"""Desacuerdo entre mapas de severidad de las estrategias (ADR-0029).

No usa la referencia EMSR859 ni calcula exactitud.
"""

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from burnsev.disagreement import (
    CLASSES,
    components,
    crosstab,
    map_name,
    restrict_to_burned,
)
from burnsev.exports import check_alignment
from burnsev.runlog import setup_logging

ALL_AOI, ALL_USES = "todas", "todos"
ALL_PIXELS, BURNED_IN_EITHER = "todos", "quemado_en_alguno"
SQUARE_METRES_PER_HECTARE = 10_000.0

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
codes: dict[str, int] = dict(params.strata_codes)
uses = list(params.strata)
unknown = [u for u in uses if u not in codes]
if unknown:
    raise KeyError(f"Estratos sin código: {unknown}")
if len(params.fire_ids) != len(snakemake.input.severity):
    raise ValueError("Número de AOI distinto del de mapas de severidad")
if len(params.fire_ids) != len(snakemake.input.labels):
    raise ValueError("Número de AOI distinto del de rásteres de estratos")

# una entrada por mapa a comparar: (índice, método) -> pares de nombres de banda
combos = [
    (index, method)
    for index in params.index_names
    for method in (params.main_method, params.sensitivity_method)
]


def group_of(index: str, method: str) -> str:
    if index not in params.main_indices:
        return "descriptivo_bai_mirbi"
    return "principal" if method == params.main_method else "sensibilidad_kde"


pair_counts: dict[tuple, np.ndarray] = {}
domain_pixels: dict[tuple, int] = {}
class_pixels: dict[tuple, np.ndarray] = {}
class_area: dict[tuple, np.ndarray] = {}
for fire_id, sev_path, lab_path in zip(
    params.fire_ids, snakemake.input.severity, snakemake.input.labels, strict=True
):
    with rasterio.open(sev_path) as sev, rasterio.open(lab_path) as lab:
        check_alignment(
            {
                "crs": str(sev.crs),
                "transform": tuple(sev.transform)[:6],
                "shape": sev.shape,
            },
            {
                "crs": str(lab.crs),
                "transform": tuple(lab.transform)[:6],
                "shape": lab.shape,
            },
        )
        bands = dict(zip(sev.descriptions, sev.read(), strict=True))
        labels = dict(zip(lab.descriptions, lab.read(), strict=True))
        pixel_ha = abs(sev.transform.a * sev.transform.e) / SQUARE_METRES_PER_HECTARE
    zone = labels["zona"] == 1
    for use in uses:
        domain = zone & (labels["estrato"] == codes[use])
        domain_pixels[fire_id, use] = int(domain.sum())
        for name, band in bands.items():
            counts = np.bincount(band[domain].ravel(), minlength=max(CLASSES) + 1)
            class_pixels[fire_id, use, name] = counts[: max(CLASSES) + 1]
            class_area[fire_id, use, name] = counts[: max(CLASSES) + 1] * pixel_ha
        for index, method in combos:
            for first, second in params.pairs:
                a = map_name(index, first, method)
                b = map_name(index, second, method)
                if a not in bands or b not in bands:
                    continue
                key = (fire_id, use, index, method, first, second)
                pair_counts[key] = crosstab(bands[a][domain], bands[b][domain])
                logger.info(
                    "%s %s %s %s %s/%s: %d píxeles con clase en ambos",
                    fire_id,
                    use,
                    index,
                    method,
                    first,
                    second,
                    int(pair_counts[key].sum()),
                )

aois = list(params.fire_ids)
aoi_labels = [ALL_AOI, *aois]
use_labels = [ALL_USES, *uses]


def members(aoi_label: str, use_label: str) -> list[tuple[str, str]]:
    return [
        (f, u)
        for f in aois
        for u in uses
        if aoi_label in (ALL_AOI, f) and use_label in (ALL_USES, u)
    ]


rows, cross_rows = [], []
for index, method in combos:
    for first, second in params.pairs:
        for aoi_label in aoi_labels:
            for use_label in use_labels:
                keys = [
                    (f, u, index, method, first, second)
                    for f, u in members(aoi_label, use_label)
                    if (f, u, index, method, first, second) in pair_counts
                ]
                if not keys:
                    continue
                counts = np.sum([pair_counts[k] for k in keys], axis=0)
                domain_total = sum(domain_pixels[k[0], k[1]] for k in keys)
                tags = {
                    "indice": index,
                    "metodo": method,
                    "grupo": group_of(index, method),
                    "estrategia_a": first,
                    "estrategia_b": second,
                    "aoi": aoi_label,
                    "uso": use_label,
                }
                for domain_label, matrix in (
                    (ALL_PIXELS, counts),
                    (BURNED_IN_EITHER, restrict_to_burned(counts)),
                ):
                    row = {**tags, "dominio": domain_label, **components(matrix)}
                    row["cobertura"] = (
                        float(counts.sum() / domain_total) if domain_total else np.nan
                    )
                    rows.append(row)
                for i, class_a in enumerate(CLASSES):
                    for j, class_b in enumerate(CLASSES):
                        cross_rows.append(
                            {
                                **tags,
                                "clase_a": class_a,
                                "clase_b": class_b,
                                "pixeles": int(counts[i, j]),
                            }
                        )

area_rows = []
maps = sorted({k[2] for k in class_pixels})
for name in maps:
    index, token, method = name.split("__")
    for aoi_label in aoi_labels:
        for use_label in use_labels:
            keys = [(f, u, name) for f, u in members(aoi_label, use_label)]
            pixels = np.sum([class_pixels[k] for k in keys], axis=0)
            hectares = np.sum([class_area[k] for k in keys], axis=0)
            for cls in (0, *CLASSES):
                area_rows.append(
                    {
                        "indice": index,
                        "estrategia": token,
                        "metodo": method,
                        "aoi": aoi_label,
                        "uso": use_label,
                        "clase": cls,
                        "pixeles": int(pixels[cls]),
                        "hectareas": float(hectares[cls]),
                    }
                )

out = snakemake.output
pd.DataFrame(rows).to_csv(out.differences, index=False)
pd.DataFrame(cross_rows).to_csv(out.crosstabs, index=False)
pd.DataFrame(area_rows).to_csv(out.areas, index=False)


def sha256(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
    return done.stdout.strip()


metadata = {
    "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
    "git_commit": git("rev-parse", "HEAD"),
    "git_con_cambios_sin_commit": bool(git("status", "--porcelain")),
    "numpy": np.__version__,
    "aoi": aois,
    "sha256": {
        str(p): sha256(p)
        for p in [*snakemake.input.severity, out.differences, out.crosstabs, out.areas]
    },
}
Path(out.metadata).write_text(
    json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
logger.info("Desacuerdo entre mapas: %d filas", len(rows))
