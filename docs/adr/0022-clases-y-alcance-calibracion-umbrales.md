# ADR-0022: Número de clases y alcance de la calibración de umbrales

| Campo | Valor |
|---|---|
| **Estado** | Aceptado |
| **Fecha** | 2026-11-16 |
| **Origen** | HU-02.1, decisión del usuario |
| **Relacionado con** | ADR-0006, ADR-0010, ADR-0014, ADR-0019, ADR-0020, OE2 |

## Contexto

ADR-0006 fijó Otsu multinivel y mínimos KDE en paralelo y delegó el número de
clases en la correspondencia con la referencia (ADR-0014). ADR-0020 redujo esa
correspondencia a una validación binaria quemado / no quemado, con lo que el
número de clases de severidad del mapa quedó sin fijar. Además, ADR-0019
prohíbe tomar el número de clases del BIC sin justificación adicional, y la
etapa 06 (HU-01.1) dejó decidido qué combinaciones van por Otsu/KDE y cuáles
por percentiles (ADR-0010), tanto a nivel pool como por incendio.

Para ejecutar la etapa 07 faltaba decidir: (i) cuántas clases separan Otsu y
KDE, (ii) sobre qué combinaciones se calculan los umbrales por incendio y
(iii) cómo se ajusta el ancho de banda del KDE en la práctica.

## Decisión

1. **Número de clases: 4** (3 umbrales por combinación): sin quemar + severidad
   baja, moderada y alta, siguiendo las clases de severidad del protocolo de
   Key y Benson (2006). Es coherente con un mapa de 3 niveles de severidad que
   colapsa a binario para la validación con EMSR859 (ADR-0020). Queda como
   parámetro `umbrales.n_clases` en `config/config.yaml`.
2. **Alcance: todas las combinaciones incendio-índice-estrato con
   `decision_final == "multimodal"`** en `multimodalidad_por_incendio.csv`, no
   solo las tres combinaciones pool con método `otsu_kde`. Así la distribución
   de umbrales por incendio (insumo del umbral regional, HU-02.2) usa toda la
   evidencia disponible; las combinaciones unimodales siguen la vía de
   percentiles (ADR-0010).
3. **Búsqueda del ancho de banda del KDE:** barrido geométrico de factores
   multiplicativos sobre el h inicial de la regla de Silverman (1986), dentro
   del rango `umbrales.kde.factor_h`. Entre los factores que producen
   exactamente `n_clases − 1` mínimos se elige el más cercano a 1 (el h más
   próximo al de Silverman), lo que hace el resultado único y determinista. Se
   usa barrido y no bisección porque la rejilla discreta de evaluación puede
   romper la monotonía local del conteo de modas.
4. **Política «no alcanzado»:** si ningún factor del rango produce el número
   esperado de mínimos, la combinación queda registrada con estado
   `no_alcanzado` y umbrales NaN. Nunca se interpola ni se inventa un umbral;
   esas combinaciones se revisan al consolidar el umbral regional.

## Consecuencias

**Positivas**
- La etapa 07 queda ejecutable con parámetros explícitos en el config.
- La concordancia entre métodos se reporta como diferencia absoluta por corte
  (`umbrales_comparacion_metodos.csv`), cerrando el pendiente de ADR-0006.

**Negativas**
- Con 4 clases, el KDE exige 3 mínimos: más combinaciones pueden terminar en
  `no_alcanzado` que con una partición binaria.

**Pendientes**
- Cuál método (Otsu o KDE) alimenta la estrategia regional si divergen
  (HU-02.2).
- Sensibilidad a `otsu_nbins` y al rango de factores del KDE (valores
  PROVISORIOS en el config).

## Referencias

- Key, C. H., & Benson, N. C. (2006). Landscape assessment (LA): Sampling and
  analysis methods. USDA Forest Service RMRS-GTR-164-CD.
- Otsu, N. (1979). *IEEE Transactions on Systems, Man, and Cybernetics*, 9(1),
  62–66. https://doi.org/10.1109/TSMC.1979.4310076
- Silverman, B. W. (1986). *Density Estimation for Statistics and Data
  Analysis*. Chapman and Hall.
