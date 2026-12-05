# Etapa 13: reglas de decisión y evaluación de exactitud (ADR-0016).
# `calibrate_decision_thresholds` usa solo MAPAS y dominios y debe tener commit
# ANTES de etiquetar la muestra.
_CMP = config["comparacion_estrategias"]


rule calibrate_decision_thresholds:
    """Umbrales de Holm calibrados en el peor reparto de la diferencia (solo mapas)."""
    input:
        domains=dominios_validacion,
        severity=severidad_validacion,
        labels=estratos_validacion,
        allocation=f"{RES}/tables/muestra_reparto.csv",
    output:
        f"{RES}/tables/umbrales_decision.csv",
    params:
        sampling=_MV,
        criteria=_CRIT,
        comparison=_CMP,
        strategies=_MAPAS_ESTRATEGIA,
        strata_codes=config["indices_export"]["estratos"]["codigos"],
        seed=config["semilla_aleatoria"],
    log:
        f"{LOGS}/calibrate_decision_thresholds.log",
    benchmark:
        "benchmarks/calibrate_decision_thresholds.tsv"
    script:
        "../scripts/13_calibrate_decision_thresholds.py"


localrules:
    calibrate_decision_thresholds,


_EXA = f"{PROC}/validacion/exactitud"


rule label_validation_sample:
    """Etiqueta de referencia y clase de cada mapa en los puntos sorteados."""
    input:
        points=f"{PROC}/validacion/muestra/muestra_validacion.csv",
        reference=f"{INT}/validacion/referencia_emsr859.gpkg",
        severity=severidad_validacion,
        labels=estratos_validacion,
    output:
        f"{_EXA}/puntos_etiquetados.csv",
    params:
        sub=_MV["submuestreo_etiqueta"],
        majority=_MV["fraccion_minima_quemado"],
        width_px=config["indices_export"]["exclusion_borde_px"],
        extra_widths=_MV["anchos_sensibilidad_px"],
        crs=config["ingesta"]["crs_trabajo"],
    log:
        f"{LOGS}/label_validation_sample.log",
    benchmark:
        "benchmarks/label_validation_sample.tsv"
    script:
        "../scripts/13_label_validation_sample.py"


rule compute_accuracy:
    """Matrices de confusión y exactitudes por mapa, AOI, uso y ancho de borde."""
    input:
        points=f"{_EXA}/puntos_etiquetados.csv",
    output:
        metrics=f"{RES}/tables/exactitud_metricas.csv",
        matrices=f"{RES}/tables/exactitud_matrices.csv",
        counts=f"{RES}/tables/exactitud_conteo_referencia.csv",
        metadata=f"{_EXA}/exactitud_metadatos.json",
    params:
        main_width=config["indices_export"]["exclusion_borde_px"],
        extra_widths=_MV["anchos_sensibilidad_px"],
        confidence=_CRIT["nivel_ic"],
        minimum_class=_MV["minimo_por_clase"],
        main_indices=_MV["indices"],
        main_methods={
            "internacional": "cortes_publicados",
            "regional": _MV["metodo_regional"],
            "adhoc": _MV["metodo_ad_hoc"],
        },
    log:
        f"{LOGS}/compute_accuracy.log",
    benchmark:
        "benchmarks/compute_accuracy.tsv"
    script:
        "../scripts/13_compute_accuracy.py"


localrules:
    label_validation_sample,
    compute_accuracy,
