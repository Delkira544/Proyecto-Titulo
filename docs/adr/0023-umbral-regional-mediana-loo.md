# ADR-0023: Umbral regional por mediana y estabilidad con CV y leave-one-out

| Campo | Valor |
|---|---|
| **Estado** | Aceptado |
| **Fecha** | 2026-11-16 |
| **Origen** | HU-02.2, decisión del usuario |
| **Relacionado con** | RF-10, OE2, ADR-0006, ADR-0010, ADR-0012, ADR-0022 |

## Contexto

La etapa 07 entrega un umbral por incendio, índice, estrato, método (Otsu o KDE)
y corte. HU-02.2 exige consolidarlos en un umbral regional con su variabilidad y
marcarlo como estable o inestable (CV ≤ 0,20), además de la validación dejando un
incendio fuera. ADR-0022 dejó abierto qué método alimenta la estrategia regional.

## Decisión

1. **Unidad:** (índice, estrato, método, corte). La combinación índice-estrato se
   juzga por método agregando sus tres cortes. Otsu y KDE se consolidan por
   separado; esta decisión no elige entre ellos.
2. **Estadísticos:** mediana como umbral regional; IQR = Q3 − Q1 (`numpy.percentile`,
   interpolación lineal); CV = desviación estándar muestral (ddof = 1) / |media| entre
   incendios; columna de apoyo IQR / |mediana|, porque el CV se infla cuando la media
   se acerca a 0 (dNBR en el corte 1).
3. **Criterio de estabilidad:** estable si CV ≤ `regional.cv_maximo` (0,20) en los
   tres cortes. El 0,20 viene del requisito de HU-02.2; **no tiene fuente académica
   verificada** y queda como PROVISORIO en `config/config.yaml`.
4. **Datos insuficientes:** con menos de `regional.minimo_incendios` (3, PROVISORIO,
   sin fuente) incendios con umbral `ok`, la unidad queda `insuficiente` y no se
   calcula CV ni LOO. Las filas `no_alcanzado` del KDE no se imputan.
5. **Leave-one-out:** para cada incendio se recalcula la mediana sin él. Se reportan
   las medianas, su rango, la desviación máxima respecto a la mediana completa, el
   incendio más influyente y si el orden de los cortes se conserva. Es un análisis
   complementario de estabilidad (ADR-0012) y no entra en el criterio de OE2.

## Consecuencias

**Positivas**
- Cada combinación tiene mediana, IQR, CV y marca de estabilidad reproducibles.
- La unidad de LOO es el incendio, coherente con la dependencia espacial interna.

**Negativas**
- El CV depende de la escala y de la media: para los cortes bajos de dNBR y RdNBR es
  muy exigente. El umbral 0,20 no distingue entre incertidumbre del método y
  heterogeneidad real entre incendios.
- Los umbrales por incendio provienen solo de combinaciones multimodales (ADR-0010):
  el regional representa esa submuestra.

**Pendientes**
- Respaldo académico del CV ≤ 0,20 y del mínimo de incendios [POR VERIFICAR].
- Elegir el método que alimenta la estrategia regional (ADR-0022).
- Validar el criterio con el profesor guía.

## Referencias

- Roberts, D. R. et al. (2017). Cross-validation strategies for data with temporal,
  spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929.
  https://doi.org/10.1111/ecog.02881 (respaldo de la validación por bloques, ADR-0012).
