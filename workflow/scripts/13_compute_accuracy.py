"""Matrices de confusión y exactitudes con estimadores estratificados (HU-04.2).

No calcula diferencias entre estrategias ni decide nada (HU-04.3).
"""

import hashlib
import itertools
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd
from scipy.stats import norm

from burnsev.accuracy import CLASS_NAMES, evaluate_map
from burnsev.runlog import setup_logging

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
points = pd.read_csv(snakemake.input.points, dtype={"aoi": str, "punto_id": str})
z = float(norm.ppf(1 - (1 - params.confidence) / 2))
main = params.main_width
points["estrato_diseno"] = points["aoi"] + "|" + points["uso"] + "|" + points["dominio"]
maps = [c.removeprefix("mapa__") for c in points.columns if c.startswith("mapa__")]


def group_of(name: str) -> str:
    index, strategy, method = name.split("__")
    if index not in params.main_indices:
        return "descriptivo_bai_mirbi"
    if params.main_methods[strategy] == method:
        return "principal"
    return "sensibilidad_kde"


def subsets(width: int):
    """(puntos, dominio) de cada ancho de borde excluido."""
    if width == 0:
        return points, np.ones(len(points), bool)
    interior = cast(pd.DataFrame, points.loc[points["dominio"] == "interior"])
    if width == main:
        return interior, np.ones(len(interior), bool)
    if width < main:
        raise ValueError(f"Ancho {width} menor que el principal no soportado")
    return interior, (interior[f"borde_{width}"] == 0).to_numpy()


metric_rows, cell_rows, count_rows = [], [], []
for width in sorted({main, *params.extra_widths}):
    data, domain = subsets(width)
    aois = ["todas", *sorted(data["aoi"].unique())]
    uses = ["todos", *sorted(data["uso"].unique())]
    for aoi, use in itertools.product(aois, uses):
        keep = np.ones(len(data), bool)
        if aoi != "todas":
            keep &= (data["aoi"] == aoi).to_numpy()
        if use != "todos":
            keep &= (data["uso"] == use).to_numpy()
        if not keep.any():
            continue
        # AOI y uso son parte del estrato: el filtro conserva estratos completos
        part = cast(pd.DataFrame, data.loc[keep])
        dom = domain[keep]
        sizes = part.groupby("estrato_diseno")["N_h"].first().to_dict()
        in_domain = part[dom]
        for cls, name in CLASS_NAMES.items():
            count = int((in_domain["referencia"] == cls).sum())
            count_rows.append(
                {
                    "ancho_borde_px": width,
                    "aoi": aoi,
                    "uso": use,
                    "clase_referencia": name,
                    "puntos": count,
                    "bajo_minimo": count < params.minimum_class,
                }
            )
        for name in maps:
            index, strategy, method = name.split("__")
            tags = {
                "indice": index,
                "estrategia": strategy,
                "metodo": method,
                "grupo": group_of(name),
                "ancho_borde_px": width,
                "analisis": "principal" if width == main else "sensibilidad",
                "aoi": aoi,
                "uso": use,
            }
            if not (part.loc[dom, f"mapa__{name}"] > 0).any():
                metric_rows.append({**tags, "metrica": "sin_mapa", "n": 0})
                continue
            metrics, cells = evaluate_map(
                part[f"mapa__{name}"].to_numpy(),
                part["referencia"].to_numpy(),
                dom,
                part["estrato_diseno"].to_numpy(),
                sizes,
                z=z,
            )
            for row in metrics:
                low_n = (
                    row["metrica"] in ("exactitud_usuario", "exactitud_productor")
                    and row["n"] < params.minimum_class
                )
                zero_se = row.get("ee") == 0 and row["metrica"] != "cobertura_mapa"
                metric_rows.append(
                    {
                        **tags,
                        **row,
                        "baja_precision": low_n,
                        "ee_cero": bool(zero_se),
                    }
                )
            cell_rows.extend({**tags, **cell} for cell in cells)

metrics_table = pd.DataFrame(metric_rows)
metrics_table.to_csv(snakemake.output.metrics, index=False)
pd.DataFrame(cell_rows).to_csv(snakemake.output.matrices, index=False)
pd.DataFrame(count_rows).to_csv(snakemake.output.counts, index=False)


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
    "puntos": len(points),
    "sha256": {
        str(p): sha256(p)
        for p in [
            snakemake.input.points,
            snakemake.output.metrics,
            snakemake.output.matrices,
            snakemake.output.counts,
        ]
    },
}
Path(snakemake.output.metadata).write_text(
    json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
logger.info("Métricas: %d filas; %d mapas", len(metrics_table), len(maps))
