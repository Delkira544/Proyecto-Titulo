# Etapa 12: muestra de validación (ADR-0028). Tres pasos separados para que la
# referencia solo defina dominios: (1) dominios interior/borde desde la geometría
# de referencia; (2) tamaño y reparto desde los MAPAS; (3) sorteo desde dominios y
# reparto. Ninguna regla compara un mapa con la referencia ni calcula exactitudes.
_MV = config["muestreo_validacion"]
_CRIT = config["criterios_decision"]
_MUESTRA = f"{PROC}/validacion/muestra"
_MAPAS_ESTRATEGIA = {
    "internacional": ("internacional", "cortes_publicados"),
    "regional": ("regional", _MV["metodo_regional"]),
    "ad_hoc": ("adhoc", _MV["metodo_ad_hoc"]),
}


rule build_sampling_domain:
    """Dominios interior / borde de la referencia dentro del marco común."""
    input:
        severity=f"{PROC}/validacion/indices/{_PROD}_{{fire_id}}_severidad_{{fecha}}.tif",
        labels=f"{PROC}/validacion/indices/{_PROD}_{{fire_id}}_estrato_{{fecha}}.tif",
        reference=f"{INT}/validacion/referencia_emsr859.gpkg",
    output:
        f"{_MUESTRA}/{_PROD}_{{fire_id}}_dominio_{{fecha}}.tif",
    params:
        indices=_MV["indices"],
        strategies=_MAPAS_ESTRATEGIA,
        strata_codes=config["indices_export"]["estratos"]["codigos"],
        width_px=config["indices_export"]["exclusion_borde_px"],
        sub=_MV["submuestreo_etiqueta"],
        majority=_MV["fraccion_minima_quemado"],
        crs=config["ingesta"]["crs_trabajo"],
    log:
        f"{LOGS}/build_sampling_domain_{{fire_id}}_{{fecha}}.log",
    benchmark:
        "benchmarks/build_sampling_domain_{fire_id}_{fecha}.tsv"
    script:
        "../scripts/12_build_sampling_domain.py"


rule plan_validation_sample:
    """Tamaño y reparto desde los mapas; falla si no cumple los criterios."""
    input:
        domains=dominios_validacion,
        severity=severidad_validacion,
        labels=estratos_validacion,
    output:
        allocation=f"{RES}/tables/muestra_reparto.csv",
        pairs=f"{RES}/tables/muestra_potencia.csv",
    params:
        sampling=_MV,
        criteria=_CRIT,
        strategies=_MAPAS_ESTRATEGIA,
        strata_codes=config["indices_export"]["estratos"]["codigos"],
        seed=config["semilla_aleatoria"],
    log:
        f"{LOGS}/plan_validation_sample.log",
    benchmark:
        "benchmarks/plan_validation_sample.tsv"
    script:
        "../scripts/12_plan_validation_sample.py"


rule draw_validation_sample:
    """Sorteo estratificado con semilla derivada. No lee mapas ni referencia."""
    input:
        domains=dominios_validacion,
        labels=estratos_validacion,
        allocation=f"{RES}/tables/muestra_reparto.csv",
    output:
        points=protected(f"{_MUESTRA}/muestra_validacion.csv"),
        metadata=f"{_MUESTRA}/muestra_validacion_metadatos.json",
    params:
        strata_codes=config["indices_export"]["estratos"]["codigos"],
        seed=config["semilla_aleatoria"],
        seed_key=_MV["clave_semilla"],
    log:
        f"{LOGS}/draw_validation_sample.log",
    benchmark:
        "benchmarks/draw_validation_sample.tsv"
    script:
        "../scripts/12_draw_validation_sample.py"


localrules:
    build_sampling_domain,
    plan_validation_sample,
    draw_validation_sample,
