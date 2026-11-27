# Etapa 11: contraste independiente del corte 1 con la zona no quemada de la calibración
# (ADR-0025). Solo se reporta: ninguna regla usa estas tablas para fijar umbrales.


rule contrast_unburned_cut:
    """Media + k desviaciones de la zona no quemada frente al corte 1 de cada método."""
    input:
        pixels=f"{PROC}/tablas/valores_pixel.parquet",
        per_fire=f"{RES}/tables/umbrales_por_incendio.csv",
        regional=f"{RES}/tables/umbral_regional_por_corte.csv",
        fires=f"{RES}/catalogo/fires.tsv",
    output:
        per_fire=f"{RES}/tables/contraste_no_quemado_por_incendio.csv",
        summary=f"{RES}/tables/contraste_no_quemado_resumen.csv",
    params:
        zone=config["contraste_no_quemado"]["zona"],
        n_sd=config["contraste_no_quemado"]["n_desviaciones"],
        recommended_pixels=config["contraste_no_quemado"]["muestra_recomendada"],
        min_pixels=config["calidad"]["minimo_estrato"]["pixeles_por_incendio"],
        index_names=config["estadistica"]["indices"],
        international=config["clasificacion"]["internacional"],
        role="calibracion",
    log:
        f"{LOGS}/contrast_unburned_cut.log",
    benchmark:
        "benchmarks/contrast_unburned_cut.tsv"
    script:
        "../scripts/11_contrast_unburned_cut.py"
