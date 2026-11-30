"""Compara las estrategias y decide según el ADR-0016 (HU-04.3)."""

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd
from scipy.stats import norm

from burnsev.comparison import correct_points, interval, mcnemar, paired_difference
from burnsev.decision import EQUIVALENCE, SUPERIORITY, holm_decide, p_value
from burnsev.runlog import setup_logging

KIND = {"internacional": SUPERIORITY, "ad_hoc": EQUIVALENCE}  # frente a la regional
INTERNATIONAL_METHOD = "cortes_publicados"
WARNING = (
    "McNemar no considera los pesos del diseño estratificado; se reporta como "
    "información y no sustenta las decisiones"
)
params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
cfg, crit, cmp = params.sampling, params.criteria, params.comparison
delta, alpha = crit["margen_equivalencia"], cmp["alfa_unilateral_familia"]
main = params.main_width
z95 = float(norm.ppf(1 - (1 - crit["nivel_ic"]) / 2))

points = pd.read_csv(snakemake.input.points, dtype={"aoi": str, "punto_id": str})
points["estrato_diseno"] = points["aoi"] + "|" + points["uso"] + "|" + points["dominio"]
thresholds = pd.read_csv(snakemake.input.thresholds)
disagreement = pd.read_csv(snakemake.input.disagreement)
interior = cast(pd.DataFrame, points.loc[points["dominio"] == "interior"])
family = [(i, a, b) for i in cfg["indices"] for a, b in cfg["comparaciones"]]
z_bonferroni = float(norm.ppf(1 - alpha / len(family)))


def column(index: str, strategy: str, method: str | None = None) -> str:
    source, default = params.strategies[strategy]
    if strategy == "internacional":
        return f"mapa__{index}__{source}__{INTERNATIONAL_METHOD}"
    return f"mapa__{index}__{source}__{method or default}"


def difference(data: pd.DataFrame, x: str, y: str, domain=None) -> dict:
    sizes = data.groupby("estrato_diseno")["N_h"].first().to_dict()
    dom = np.ones(len(data), bool) if domain is None else np.asarray(domain, bool)
    return paired_difference(
        data[x].to_numpy(),
        data[y].to_numpy(),
        data["referencia"].to_numpy(),
        dom,
        data["estrato_diseno"].to_numpy(),
        sizes,
    )


# --- 1) Familia de 4 decisiones (principal: interior, ancho principal) ---
rows, p_values, calibrated = [], [], []
for index, a, b in family:
    result = difference(interior, column(index, a), column(index, b))
    if result["cobertura"] != 1:
        raise ValueError(f"{index} {a} vs {b}: el marco principal tiene huecos")
    kind = KIND[b]
    diff, se = result["diferencia"], result["ee"]
    p_values.append(p_value(kind, diff, se, delta))
    selected = (thresholds["indice"] == index) & (
        thresholds["comparacion"] == f"{a}_vs_{b}"
    )
    steps = cast(pd.DataFrame, thresholds.loc[selected]).sort_values(by="paso_holm")
    if len(steps) != len(family) or set(steps["tipo"]) != {kind}:
        raise ValueError(f"Umbrales calibrados incompletos para {index} {b}")
    calibrated.append(steps["umbral_calibrado"].tolist())
    low, high = interval(diff, se, z95)
    blow, bhigh = interval(diff, se, z_bonferroni)
    key = f"{index}: {a} vs {b}"
    psi = float(
        disagreement.loc[disagreement["comparacion"] == key, "discrepancia"].iloc[0]
    )
    rows.append(
        {
            "indice": index,
            "comparacion": f"{a}_vs_{b}",
            "tipo": kind,
            "diferencia": diff,
            "ee": se,
            "ic95_inf": low,
            "ic95_sup": high,
            "bonferroni_inf": blow,
            "bonferroni_sup": bhigh,
            "puntos": result["puntos"],
            "discrepancia_mapas": psi,
            "psi_menor_que_delta": bool(psi < delta),
        }
    )
for row, decision, limits in zip(
    rows, holm_decide(p_values, alpha, calibrated), calibrated, strict=True
):
    row.update(decision)
    row["umbral_calibrado_paso"] = limits[decision["paso"] - 1]
    row["nivel_nominal_paso"] = alpha / (len(family) - decision["paso"] + 1)
    if row["tipo"] == SUPERIORITY:
        crosses = row["bonferroni_inf"] <= 0
        row["favorece_internacional_descriptivo"] = bool(row["ic95_sup"] < 0)
    else:
        crosses = row["bonferroni_inf"] <= -delta or row["bonferroni_sup"] >= delta
        row["favorece_internacional_descriptivo"] = False
    row["bonferroni_cruza_limite"] = bool(crosses)
decisions = pd.DataFrame(rows)
decisions.to_csv(snakemake.output.decisions, index=False)

# --- 2) McNemar informativo: tres pares, en los índices principales ---
pairs = [tuple(p) for p in cfg["comparaciones"]] + [
    tuple(p) for p in cmp["pares_descriptivos"]
]
mc_rows = []
for index in cfg["indices"]:
    for a, b in pairs:
        ref = interior["referencia"].to_numpy()
        result = mcnemar(
            correct_points(interior[column(index, a)].to_numpy(), ref),
            correct_points(interior[column(index, b)].to_numpy(), ref),
        )
        mc_rows.append(
            {
                "indice": index,
                "a": a,
                "b_estrategia": b,
                **result,
                "puntos": len(interior),
                "advertencia": WARNING,
            }
        )
pd.DataFrame(mc_rows).to_csv(snakemake.output.mcnemar, index=False)

# --- 3) Análisis descriptivos (sin decisión) ---
descriptive = []


def add(analysis, index, a, b, method, width, aoi, use, data, x, y, domain=None):
    if domain is None:
        domain = np.ones(len(data), bool)
    mask = np.asarray(domain, bool)
    if not (mask & (data[x] > 0).to_numpy() & (data[y] > 0).to_numpy()).any():
        return
    result = difference(data, x, y, mask)
    low, high = interval(result["diferencia"], result["ee"], z95)
    descriptive.append(
        {
            "analisis": analysis,
            "indice": index,
            "a": a,
            "b_estrategia": b,
            "metodo": method,
            "ancho_borde_px": width,
            "aoi": aoi,
            "uso": use,
            **result,
            "ic95_inf": low,
            "ic95_sup": high,
        }
    )


def part(data: pd.DataFrame, key: str, value: str) -> pd.DataFrame:
    return cast(pd.DataFrame, data.loc[data[key] == value])


for index in cfg["indices"]:
    for a, b in pairs:
        x, y = column(index, a), column(index, b)
        base = (index, a, b, "principal")
        if (a, b) in [tuple(p) for p in cmp["pares_descriptivos"]]:
            add("par_descriptivo", *base, main, "todas", "todos", interior, x, y)
        for width in cfg["anchos_sensibilidad_px"]:
            if width == 0:
                data, domain = points, None
            else:
                data, domain = interior, interior[f"borde_{width}"] == 0
            add("ancho_borde", *base, width, "todas", "todos", data, x, y, domain)
        for aoi in sorted(interior["aoi"].unique()):
            add("por_aoi", *base, main, aoi, "todos", part(interior, "aoi", aoi), x, y)
        for use in sorted(interior["uso"].unique()):
            add("por_uso", *base, main, "todas", use, part(interior, "uso", use), x, y)
    # KDE como sensibilidad del método (ADR-0027)
    for a, b in pairs:
        x = column(index, a, "kde_minimo")
        y = column(index, b, "kde_minimo")
        add(
            "metodo_kde",
            index,
            a,
            b,
            "kde_minimo",
            main,
            "todas",
            "todos",
            interior,
            x,
            y,
        )
# BAI y MIRBI: solo regional frente a ad hoc (sin internacional)
for index in [i for i in params.all_indices if i not in cfg["indices"]]:
    for method in ("otsu_multinivel", "kde_minimo"):
        add(
            "bai_mirbi",
            index,
            "regional",
            "ad_hoc",
            method,
            main,
            "todas",
            "todos",
            interior,
            column(index, "regional", method),
            column(index, "ad_hoc", method),
        )
pd.DataFrame(descriptive).to_csv(snakemake.output.descriptive, index=False)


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
    "sha256": {
        str(p): sha256(p)
        for p in [
            snakemake.input.points,
            snakemake.input.thresholds,
            snakemake.input.disagreement,
            snakemake.output.decisions,
            snakemake.output.mcnemar,
            snakemake.output.descriptive,
        ]
    },
}
Path(snakemake.output.metadata).write_text(
    json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
logger.info("Decisiones, McNemar y análisis descriptivos escritos")
