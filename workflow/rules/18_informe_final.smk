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


_MAPAS = config["informe_final"]["mapas_estudio"]


rule plot_study_maps:
    """Zona de estudio e incendios de calibración en el CRS del proyecto."""
    input:
        regions=config["rutas"]["regiones"],
        communes=_MAPAS["comunas"],
        provinces=_MAPAS["provincias"],
        fires=[shapefile_de_temporada(t) for t in _MAPAS["temporadas"]],
    output:
        zone=f"{RES}/figures/final/zona_estudio.pdf",
        fires=f"{RES}/figures/final/incendios_calibracion.pdf",
        monthly=f"{RES}/figures/final/ocurrencia_mensual.pdf",
    params:
        monthly=_MAPAS["ocurrencia_mensual_pct"],
        seasons=_MAPAS["temporadas"],
        colors=_MAPAS["colores"],
        crs=_MAPAS["crs"],
        continental_box=_MAPAS["caja_continental"],
        simplify_m=_MAPAS["simplificar_m"],
        region_code=config["seleccion"]["region_codigo"],
        region_column=config["validacion_emsr859"]["region_columna"],
    log:
        f"{LOGS}/plot_study_maps.log",
    benchmark:
        "benchmarks/plot_study_maps.tsv"
    script:
        "../scripts/18_plot_study_maps.py"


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
            f"{RES}/figures/final/zona_estudio.pdf",
            f"{RES}/figures/final/incendios_calibracion.pdf",
            f"{RES}/figures/final/ocurrencia_mensual.pdf",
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
