# Etapa 17 (HU-05.2): tablas LaTeX y cifras del informe, generadas desde results/tables/.
# Ninguna cifra de la tesis se escribe a mano: el documento las incluye con \input y \cifra...
_TEX = f"{RES}/tables/latex"


rule build_report_tables:
    """Fragmentos tabular y macros de cifras del informe, desde las tablas del flujo."""
    input:
        metrics=f"{RES}/tables/exactitud_metricas.csv",
        decisions=f"{RES}/tables/comparacion_decisiones.csv",
        mcnemar=f"{RES}/tables/comparacion_mcnemar.csv",
        descriptive=f"{RES}/tables/comparacion_descriptiva.csv",
        disagreement=f"{RES}/tables/severidad_desacuerdo_mapas.csv",
        differences=f"{RES}/tables/severidad_umbrales_diferencias.csv",
        stability=f"{RES}/tables/estabilidad_resumen.csv",
        allocation=f"{RES}/tables/muestra_reparto.csv",
        per_fire=f"{RES}/tables/umbrales_por_incendio.csv",
        regional=f"{RES}/tables/umbral_regional_por_corte.csv",
    output:
        macros=f"{_TEX}/cifras.tex",
        directory=directory(f"{_TEX}/tablas"),
        figure=f"{RES}/figures/exactitud_estrategias.png",
        figure_cv=f"{RES}/figures/estabilidad_cv.png",
        figure_fires=f"{RES}/figures/umbrales_por_incendio.png",
    params:
        dpi=config["estadistica"]["figuras_dpi"],
        cv_max=config["regional"]["cv_maximo"],
        international=config["clasificacion"]["internacional"],
        published_cv=config["literatura_comparacion"]["parks2014_cv"],
    log:
        f"{LOGS}/build_report_tables.log",
    benchmark:
        "benchmarks/build_report_tables.tsv"
    script:
        "../scripts/17_build_report_tables.py"


localrules:
    build_report_tables,
