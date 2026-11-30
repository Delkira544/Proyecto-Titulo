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
