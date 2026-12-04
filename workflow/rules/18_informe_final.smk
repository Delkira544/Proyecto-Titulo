# Etapa 18 (HU-05.2): tablas, mapas y figuras del informe final y de sus anexos, y
# copia de todo lo generado a la carpeta del informe (informe-final/generado/).
_FIN = f"{RES}/tables/latex_final"
_DEST = config["informe_final"]["carpeta"] + "/generado"


rule build_final_report_assets:
    """Tablas de datos, calibración y anexos; mapas del evento y áreas por clase."""
    input:
        fires=f"{RES}/tables/resumen_incendios.csv",
        statistics=f"{RES}/tables/estadisticos_indice_estrato.csv",
        pool=f"{RES}/tables/multimodalidad_pool.csv",
        sufficiency=f"{RES}/tables/suficiencia_estratos.csv",
        validation=f"{RES}/catalogo/catalogo_validacion_revisado.csv",
        scenes=lambda wildcards: [
            f"{PROC}/validacion/indices/{_PROD}_{f}_escenas_{d}.csv"
            for f, d in usables_validacion()
        ],
        layers=f"{RES}/tables/emsr859_capas_aoi.tsv",
        regional=f"{RES}/tables/umbral_regional_por_corte.csv",
        adhoc=f"{RES}/tables/umbrales_adhoc_evento.csv",
        contrast=f"{RES}/tables/contraste_no_quemado_resumen.csv",
        metrics=f"{RES}/tables/exactitud_metricas.csv",
        areas=f"{RES}/tables/severidad_area_clases.csv",
        disagreement=f"{RES}/tables/severidad_desacuerdo_mapas.csv",
        severity=severidad_validacion,
        labels=estratos_validacion,
        reference=f"{INT}/validacion/referencia_emsr859.gpkg",
    output:
        tables=directory(f"{_FIN}/tablas"),
        map_dnbr=f"{RES}/figures/final/mapa_evento_dnbr.pdf",
        map_rdnbr=f"{RES}/figures/final/mapa_evento_rdnbr.pdf",
        area_figure=f"{RES}/figures/final/areas_por_clase.pdf",
    params:
        dpi=config["estadistica"]["figuras_dpi"],
    log:
        f"{LOGS}/build_final_report_assets.log",
    benchmark:
        "benchmarks/build_final_report_assets.tsv"
    script:
        "../scripts/18_build_final_report_assets.py"


rule export_report_assets:
    """Copia tablas, cifras y figuras generadas a la carpeta del informe final.

    No forma parte de ``rule all``: la carpeta del informe no se versiona.
    """
    input:
        macros=f"{RES}/tables/latex/cifras.tex",
        tables=f"{RES}/tables/latex/tablas",
        final_tables=f"{_FIN}/tablas",
        figures=[
            f"{RES}/figures/final/mapa_evento_dnbr.pdf",
            f"{RES}/figures/final/mapa_evento_rdnbr.pdf",
            f"{RES}/figures/final/areas_por_clase.pdf",
            f"{RES}/figures/exactitud_estrategias.png",
            f"{RES}/figures/estabilidad_cv.png",
            f"{RES}/figures/umbrales_por_incendio.png",
            f"{RES}/figures/histogramas_indice_estrato.png",
            f"{RES}/figures/cajas_indice_estrato.png",
            f"{RES}/figures/panorama_incendios.png",
            f"{RES}/figures/multimodalidad_discordantes.png",
        ],
    output:
        directory(_DEST),
    log:
        f"{LOGS}/export_report_assets.log",
    shell:
        "mkdir -p {output}/tablas {output}/figuras 2> {log} && "
        "cp {input.macros} {output}/ 2>> {log} && "
        "cp {input.tables}/*.tex {input.final_tables}/*.tex {output}/tablas/ "
        "2>> {log} && cp {input.figures} {output}/figuras/ 2>> {log}"


localrules:
    build_final_report_assets,
    export_report_assets,
