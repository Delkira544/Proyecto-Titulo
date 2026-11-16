# Etapa 07: umbrales Otsu multinivel y mínimos KDE por combinación multimodal (ADR-0006).
# El pretratamiento (zona y recorte) se toma de `multimodalidad` para que no pueda
# divergir del de la etapa 06, que decidió qué combinaciones llegan hasta aquí.


rule compute_fire_thresholds:
    """Otsu y KDE por combinación incendio-índice-estrato multimodal (HU-02.1)."""
    input:
        pixels=f"{PROC}/tablas/valores_pixel.parquet",
        decisions=f"{RES}/tables/multimodalidad_por_incendio.csv",
        fires=f"{RES}/catalogo/fires.tsv",
    output:
        thresholds=f"{RES}/tables/umbrales_por_incendio.csv",
        comparison=f"{RES}/tables/umbrales_comparacion_metodos.csv",
    params:
        umbrales=config["umbrales"],
        zone=config["multimodalidad"]["zona"],
        clip_pct=config["multimodalidad"]["recorte_percentil"],
        min_pixels=config["calidad"]["minimo_estrato"]["pixeles_por_incendio"],
        seed=config["semilla_aleatoria"],
        role="calibracion",
    threads: 4
    log:
        f"{LOGS}/compute_fire_thresholds.log",
    benchmark:
        f"benchmarks/compute_fire_thresholds.tsv"
    script:
        "../scripts/07_compute_thresholds.py"
