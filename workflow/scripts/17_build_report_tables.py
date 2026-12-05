# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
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
per_fire = read(inp.per_fire)
regional = read(inp.regional)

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
    "tab_cv_parks.tex": report.table_cv_comparison(
        read(inp.regional), params.published_cv
    ),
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
        "regional": regional,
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


STRATA = ("forestal", "otras")


def plot_cv(table: pd.DataFrame, path: str, dpi: int, cv_max: float) -> None:
    """Coeficiente de variación y dispersión relativa de cada corte regional (Otsu)."""
    main = table[
        (table["metodo"] == "otsu_multinivel")
        & table["indice"].isin(report.INDEX_NAMES)
        & table["estrato"].isin(STRATA)
    ].sort_values(["indice", "estrato", "corte_k"])
    labels = [
        f"{report.INDEX_NAMES[r.indice]}\n{r.estrato}\ncorte {int(r.corte_k)}"
        for r in main.itertuples()
    ]
    x = range(len(main))
    fig, ax = plt.subplots(figsize=(10, 3.8))
    colors = ["C2" if s == "estable" else "C3" for s in main["estado_corte"]]
    ax.bar(x, main["cv"], color=colors, alpha=0.85, label="CV entre incendios")
    ax.plot(x, main["iqr_rel"], "kD", ms=5, label="IQR / |mediana|")
    ax.axhline(cv_max, color="k", ls="--", lw=1)
    ax.text(
        len(main) - 0.5,
        cv_max + 0.01,
        f"criterio CV = {cv_max:.2f}".replace(".", ","),
        ha="right",
        fontsize=8,
    )
    for i, row in enumerate(main.itertuples()):
        ax.text(
            i, row.cv + 0.01, f"{row.cv:.2f}".replace(".", ","), ha="center", fontsize=7
        )
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("Variación relativa (verde: estable; rojo: inestable)")
    ax.set_title("Estabilidad entre incendios de los cortes regionales (Otsu)")
    ax.legend(fontsize=8, loc="upper right", bbox_to_anchor=(1.0, 0.9))
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi)
    plt.close(fig)


def plot_fires(
    per_fire: pd.DataFrame,
    table: pd.DataFrame,
    path: str,
    dpi: int,
    international: dict,
) -> None:
    """Umbral de cada incendio, mediana regional y corte internacional (Otsu)."""
    cuts = {
        "dnbr": international["dnbr"],
        "rdnbr": [c / 1000 for c in international["rdnbr_x1000"]],
    }
    data = per_fire[
        (per_fire["metodo"] == "otsu_multinivel")
        & (per_fire["estado"] == "ok")
        & per_fire["indice"].isin(report.INDEX_NAMES)
        & per_fire["estrato"].isin(STRATA)
    ]
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.5), sharex=True)
    for row, index in enumerate(report.INDEX_NAMES):
        for col, stratum in enumerate(STRATA):
            ax = axes[row][col]
            for k in (1, 2, 3):
                values = data[
                    (data["indice"] == index)
                    & (data["estrato"] == stratum)
                    & (data["corte_k"] == k)
                ]["umbral"].to_numpy()
                jitter = (pd.Series(range(len(values))) % 7 - 3) * 0.04
                ax.scatter(k + jitter, values, s=14, alpha=0.6, color="C0")
                ax.boxplot(values, positions=[k], widths=0.5, showfliers=False)
                med = table[
                    (table["metodo"] == "otsu_multinivel")
                    & (table["indice"] == index)
                    & (table["estrato"] == stratum)
                    & (table["corte_k"] == k)
                ]["mediana"].iloc[0]
                ax.hlines(
                    med,
                    k - 0.3,
                    k + 0.3,
                    color="C3",
                    lw=2,
                    label="Mediana regional" if k == 1 else None,
                )
                ax.hlines(
                    cuts[index][k - 1],
                    k - 0.3,
                    k + 0.3,
                    color="C2",
                    lw=2,
                    ls="--",
                    label="Corte internacional" if k == 1 else None,
                )
            ax.set_title(f"{report.INDEX_NAMES[index]}, {stratum}", fontsize=10)
            ax.set_xticks([1, 2, 3])
            ax.set_xticklabels(["corte 1", "corte 2", "corte 3"])
            ax.grid(axis="y", alpha=0.3)
            if col == 0:
                ax.set_ylabel("Umbral (escala del índice)")
    axes[0][0].legend(fontsize=8, loc="upper left")
    fig.suptitle(
        "Umbrales de Otsu por incendio (puntos) y su dispersión entre incendios"
    )
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi)
    plt.close(fig)


plot_cv(regional, snakemake.output.figure_cv, params.dpi, params.cv_max)
plot_fires(
    per_fire, regional, snakemake.output.figure_fires, params.dpi, params.international
)
logger.info(
    "%d tablas y %d cifras escritas en %s", len(fragments), len(macros), out_dir
)
