# Etapa 14 (HU-04.3): decisiones de superioridad y equivalencia y McNemar
# informativo, según el ADR-0016. Los umbrales calibrados vienen de la etapa 13.


rule compare_strategies:
    """Decisiones con la diferencia ponderada; McNemar solo como información."""
    input:
        points=f"{PROC}/validacion/exactitud/puntos_etiquetados.csv",
        thresholds=f"{RES}/tables/umbrales_decision.csv",
        disagreement=f"{RES}/tables/muestra_potencia.csv",
    output:
        decisions=f"{RES}/tables/comparacion_decisiones.csv",
        mcnemar=f"{RES}/tables/comparacion_mcnemar.csv",
        descriptive=f"{RES}/tables/comparacion_descriptiva.csv",
        metadata=f"{PROC}/validacion/exactitud/comparacion_metadatos.json",
    params:
        sampling=_MV,
        criteria=_CRIT,
        comparison=_CMP,
        strategies=_MAPAS_ESTRATEGIA,
        main_width=config["indices_export"]["exclusion_borde_px"],
        all_indices=config["estadistica"]["indices"],
    log:
        f"{LOGS}/compare_strategies.log",
    benchmark:
        "benchmarks/compare_strategies.tsv"
    script:
        "../scripts/14_compare_strategies.py"


localrules:
    compare_strategies,
