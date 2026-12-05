# Etapa 16 (ADR-0030): estabilidad de los umbrales regionales ante la semilla y los datos.
# Repite el cálculo de la etapa 07 y mide cuánto se mueve el umbral regional. Solo
# calibración: no cambia ningún umbral ni mapa (ADR-0027).
_EST = config["estabilidad_umbrales"]


rule test_threshold_stability:
    """Cambio del umbral regional con 20 semillas y con el 90 % de los píxeles."""
    input:
        pixels=f"{PROC}/tablas/valores_pixel.parquet",
        decisions=f"{RES}/tables/multimodalidad_por_incendio.csv",
        fires=f"{RES}/catalogo/fires.tsv",
        regional=f"{RES}/tables/umbral_regional_por_corte.csv",
    output:
        seed=f"{RES}/tables/estabilidad_semilla.csv",
        data=f"{RES}/tables/estabilidad_datos.csv",
        summary=f"{RES}/tables/estabilidad_resumen.csv",
        metadata=f"{PROC}/tablas/estabilidad_metadatos.json",
    params:
        umbrales=config["umbrales"],
        stability=_EST,
        zone=config["multimodalidad"]["zona"],
        clip_pct=config["multimodalidad"]["recorte_percentil"],
        min_pixels=config["calidad"]["minimo_estrato"]["pixeles_por_incendio"],
        seed=config["semilla_aleatoria"],
        role="calibracion",
    threads: 8
    log:
        f"{LOGS}/test_threshold_stability.log",
    benchmark:
        "benchmarks/test_threshold_stability.tsv"
    script:
        "../scripts/16_test_threshold_stability.py"
