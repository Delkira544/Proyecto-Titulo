# Etapa 10 (HU-03.2): mapas de severidad del evento por AOI, índice y estrategia (internacional,
# regional y ad hoc). Misma grilla que los índices y misma codificación de clases (ADR-0024).
_CLS = config["clasificacion"]
_UMB = config["umbrales"]


rule compute_adhoc_thresholds:
    """Otsu y KDE sobre el propio evento, por AOI, estrato e índice (ad hoc)."""
    input:
        indices=indices_validacion,
        labels=estratos_validacion,
    output:
        thresholds=f"{RES}/tables/umbrales_adhoc_evento.csv",
    params:
        fire_ids=lambda wildcards: [f for f, _ in usables_validacion()],
        index_names=config["estadistica"]["indices"],
        umbrales=_UMB,
        zone=config["multimodalidad"]["zona"],
        clip_pct=config["multimodalidad"]["recorte_percentil"],
        min_pixels=config["calidad"]["minimo_estrato"]["pixeles_por_incendio"],
        seed=config["semilla_aleatoria"],
        nodata=config["indices_export"]["nodata"],
        strata_codes=config["indices_export"]["estratos"]["codigos"],
    threads: 4
    log:
        f"{LOGS}/compute_adhoc_thresholds.log",
    benchmark:
        "benchmarks/compute_adhoc_thresholds.tsv"
    script:
        "../scripts/10_compute_adhoc_thresholds.py"


rule classify_event_severity:
    """Clasifica una AOI con las tres estrategias; un GeoTIFF uint8 multibanda."""
    input:
        indices=f"{PROC}/validacion/indices/{_PROD}_{{fire_id}}_indices_{{fecha}}.tif",
        labels=f"{PROC}/validacion/indices/{_PROD}_{{fire_id}}_estrato_{{fecha}}.tif",
        regional=f"{RES}/tables/umbral_regional_por_corte.csv",
        adhoc=f"{RES}/tables/umbrales_adhoc_evento.csv",
    output:
        raster=f"{PROC}/validacion/indices/{_PROD}_{{fire_id}}_severidad_{{fecha}}.tif",
        counts=f"{PROC}/validacion/indices/{_PROD}_{{fire_id}}_severidad_conteo_{{fecha}}.csv",
    params:
        n_classes=_UMB["n_clases"],
        methods=_UMB["metodos"],
        international=_CLS["internacional"],
        classes=_CLS["clases"],
        index_names=config["estadistica"]["indices"],
        nodata=config["indices_export"]["nodata"],
        strata_codes=config["indices_export"]["estratos"]["codigos"],
    log:
        f"{LOGS}/classify_event_severity_{{fire_id}}_{{fecha}}.log",
    benchmark:
        "benchmarks/classify_event_severity_{fire_id}_{fecha}.tsv"
    script:
        "../scripts/10_classify_event_severity.py"


rule summarize_severity_counts:
    """Une los conteos de clases de todas las AOI."""
    input:
        lambda wildcards: [
            f"{PROC}/validacion/indices/{_PROD}_{f}_severidad_conteo_{d}.csv"
            for f, d in usables_validacion()
        ],
    output:
        f"{RES}/tables/severidad_conteo_clases.csv",
    log:
        f"{LOGS}/summarize_severity_counts.log",
    run:
        pd.concat([pd.read_csv(f) for f in input]).to_csv(output[0], index=False)


localrules:
    summarize_severity_counts,
