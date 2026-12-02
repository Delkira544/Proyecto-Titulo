# Etapa 15 (ADR-0029): comparación de la severidad entre estrategias sin referencia externa:
# diferencia entre cortes y desacuerdo entre mapas. Descriptiva; no decide nada y no usa EMSR859.
_CS = config["comparacion_severidad"]
_SEV = f"{PROC}/validacion/severidad"


rule compare_severity_thresholds:
    """Cortes internacional, regional y ad hoc lado a lado, con sus diferencias."""
    input:
        regional=f"{RES}/tables/umbral_regional_por_corte.csv",
        loo=f"{RES}/tables/umbral_regional_loo_resumen.csv",
        adhoc=f"{RES}/tables/umbrales_adhoc_evento.csv",
    output:
        f"{RES}/tables/severidad_umbrales_diferencias.csv",
    params:
        international=config["clasificacion"]["internacional"],
        n_classes=config["umbrales"]["n_clases"],
    log:
        f"{LOGS}/compare_severity_thresholds.log",
    benchmark:
        "benchmarks/compare_severity_thresholds.tsv"
    script:
        "../scripts/15_compare_severity_thresholds.py"


rule compare_severity_maps:
    """Desacuerdo de cantidad y de asignación entre los mapas de severidad por par."""
    input:
        severity=severidad_validacion,
        labels=estratos_validacion,
    output:
        differences=f"{RES}/tables/severidad_desacuerdo_mapas.csv",
        crosstabs=f"{RES}/tables/severidad_matrices_cruce.csv",
        areas=f"{RES}/tables/severidad_area_clases.csv",
        metadata=f"{_SEV}/severidad_metadatos.json",
    params:
        fire_ids=lambda wildcards: [f for f, _ in usables_validacion()],
        pairs=_CS["pares"],
        index_names=config["estadistica"]["indices"],
        main_indices=_CS["indices_principales"],
        main_method=_CS["metodo_principal"],
        sensitivity_method=_CS["metodo_sensibilidad"],
        strata=_CS["estratos"],
        strata_codes=config["indices_export"]["estratos"]["codigos"],
    log:
        f"{LOGS}/compare_severity_maps.log",
    benchmark:
        "benchmarks/compare_severity_maps.tsv"
    script:
        "../scripts/15_compare_severity_maps.py"


localrules:
    compare_severity_thresholds,
    compare_severity_maps,
