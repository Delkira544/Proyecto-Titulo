"""Tablas LaTeX y cifras del informe, generadas desde results/tables/ (HU-05.2)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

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


def plot_accuracy(frame: pd.DataFrame, path: str, dpi: int) -> None:
    """Exactitud global, de usuario y de productor (quemado) con IC 95 %."""
    main = report.principal_metrics(frame)
    main = main[(main["aoi"] == "todas") & (main["uso"] == "todos")]
    series = [
        ("exactitud_global", "ambas", "Global", "o"),
        ("exactitud_usuario", "quemado", "Usuario (quemado)", "s"),
        ("exactitud_productor", "quemado", "Productor (quemado)", "^"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
    for ax, (index, label) in zip(axes, report.INDEX_NAMES.items(), strict=True):
        for k, (metric, cls, name, marker) in enumerate(series):
            for x, strategy in enumerate(report.STRATEGIES):
                sub = pd.DataFrame(
                    main[(main["indice"] == index) & (main["estrategia"] == strategy)]
                )
                row = next(
                    r
                    for r in sub.to_dict("records")
                    if r["metrica"] == metric and r["clase"] == cls
                )
                low = 100 * (row["valor"] - row["ic_inf"])
                high = 100 * (row["ic_sup"] - row["valor"])
                ax.errorbar(
                    x + (k - 1) * 0.22,
                    100 * row["valor"],
                    yerr=[[low], [high]],
                    fmt=marker,
                    color=f"C{k}",
                    capsize=3,
                    label=name if x == 0 else None,
                )
        ax.set_xticks(range(len(report.STRATEGIES)))
        ax.set_xticklabels(list(report.STRATEGIES.values()))
        ax.set_title(label)
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylabel("Exactitud (%)")
    axes[0].legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi)
    plt.close(fig)


plot_accuracy(metrics, snakemake.output.figure, params.dpi)
logger.info(
    "%d tablas y %d cifras escritas en %s", len(fragments), len(macros), out_dir
)
