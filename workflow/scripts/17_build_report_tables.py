"""Tablas LaTeX y cifras del informe, generadas desde results/tables/ (HU-05.2)."""

from pathlib import Path

import pandas as pd

from burnsev import report
from burnsev.runlog import setup_logging

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
inp = snakemake.input


def read(path: str) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"aoi": str})


metrics = read(inp.metrics)
decisions = read(inp.decisions)
mcnemar = read(inp.mcnemar)
descriptive = read(inp.descriptive)
disagreement = read(inp.disagreement)
differences = read(inp.differences)
stability = read(inp.stability)
allocation = read(inp.allocation)

fragments = {
    "tab_cortes.tex": report.table_cuts(differences),
    "tab_muestra.tex": report.table_sample(allocation),
    "tab_exactitud.tex": report.table_accuracy(metrics),
    "tab_decisiones.tex": report.table_decisions(decisions),
    "tab_mcnemar.tex": report.table_mcnemar(mcnemar),
    "tab_sensibilidad.tex": report.table_sensitivity(decisions, descriptive),
    "tab_estratos.tex": report.table_strata(metrics),
    "tab_severidad.tex": report.table_severity(disagreement),
    "tab_estabilidad.tex": report.table_stability(stability),
}
out_dir = Path(snakemake.output.directory)
out_dir.mkdir(parents=True, exist_ok=True)
for name, text in fragments.items():
    (out_dir / name).write_text(text, encoding="utf-8")
macros = report.build_macros(
    {
        "metricas": metrics,
        "decisiones": decisions,
        "mcnemar": mcnemar,
        "descriptiva": descriptive,
        "desacuerdo": disagreement,
        "estabilidad": stability,
        "reparto": allocation,
    }
)
Path(snakemake.output.macros).write_text(report.macro_file(macros), encoding="utf-8")
logger.info(
    "%d tablas y %d cifras escritas en %s", len(fragments), len(macros), out_dir
)
