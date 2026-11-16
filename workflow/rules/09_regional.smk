# Etapa 09: umbral regional calibrado (mediana, IQR, CV) y estabilidad dejando un incendio
# fuera (HU-02.2, ADR-0012, ADR-0023). Los métodos Otsu y KDE se consolidan por separado.


rule consolidate_regional_thresholds:
    """Mediana, IQR y CV entre incendios por índice-estrato-método-corte (HU-02.2)."""
    input:
        thresholds=f"{RES}/tables/umbrales_por_incendio.csv",
        fires=f"{RES}/catalogo/fires.tsv",
    output:
        per_cut=f"{RES}/tables/umbral_regional_por_corte.csv",
        combination=f"{RES}/tables/umbral_regional_combinacion.csv",
    params:
        cv_max=config["regional"]["cv_maximo"],
        min_fires=config["regional"]["minimo_incendios"],
        role="calibracion",
    log:
        f"{LOGS}/consolidate_regional_thresholds.log",
    benchmark:
        f"benchmarks/consolidate_regional_thresholds.tsv"
    script:
        "../scripts/09_consolidate_regional_thresholds.py"


rule run_loo_stability:
    """Validación cruzada dejando un incendio fuera sobre la mediana (HU-02.2)."""
    input:
        thresholds=f"{RES}/tables/umbrales_por_incendio.csv",
        fires=f"{RES}/catalogo/fires.tsv",
    output:
        iterations=f"{RES}/tables/umbral_regional_loo_iteraciones.csv",
        summary=f"{RES}/tables/umbral_regional_loo_resumen.csv",
    params:
        min_fires=config["regional"]["minimo_incendios"],
        role="calibracion",
    log:
        f"{LOGS}/run_loo_stability.log",
    benchmark:
        f"benchmarks/run_loo_stability.tsv"
    script:
        "../scripts/09_run_loo_stability.py"
