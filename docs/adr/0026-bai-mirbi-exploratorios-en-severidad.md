# ADR-0026: Tratar como exploratorias las clases de severidad de BAI y MIRBI

| Campo | Valor |
|---|---|
| **Estado** | Propuesto |
| **Fecha** | 2026-11-27 |
| **Origen** | Verificación de las fórmulas de BAI y MIRBI en las fuentes originales |
| **Relacionado con** | ADR-0005, ADR-0016, ADR-0020, ADR-0022, ADR-0023, ADR-0024 |

## Contexto

El diseño trata dNBR, RdNBR, BAI y MIRBI como índices principales de severidad,
con cuatro clases. Chuvieco et al. (2002) y Trigg y Flasse (2001) respaldan las
fórmulas de BAI y MIRBI y su capacidad para distinguir lo quemado, pero no
definen ni validan niveles de severidad.

En una búsqueda acotada, no sistemática, no se halló una fuente que entregue o
valide cortes de cuatro clases para BAI o MIRBI de la escena posterior. Los
estudios leídos que miden su relación con la severidad usan otros sensores, otras
bandas o, en parte, versiones diferenciadas (dBAI, dMIRBI):

- Schepers et al. (2014): R² agrupado con GeoCBI modificado de 0,40 para MIRBI
  y 0,26 para BAI. Su MIRBI usa una banda en 1302 nm, no equivalente a B11.
- Güney et al. (2023): tau de Kendall con GeoCBI en Sentinel-2 de 0,13 para dBAI
  y 0,54 para dMIRBI, frente a 0,75 para dNBR y 0,74 para RdNBR.
- McCarley et al. (2018): MIRBI separa cada tramo de cambio de dosel respecto de
  lo no quemado en un incendio; no compara niveles entre sí ni entrega cortes.

El 2026-11-28 las cifras citadas de Schepers y Güney se cotejaron con los PDF
publicados y coinciden. **Reserva sobre BAI:** ambos artículos imprimen una
fórmula con sumas dentro de los cuadrados, distinta de la resta de Chuvieco et
al. (2002); Schepers además omite el segundo cuadrado. No se sabe si es una
errata o si así se calculó. Por eso sus resultados de BAI y dBAI **no se usan
como evidencia de que BAI rinda mal**. La propuesta se apoya en que no se halló
respaldo para cortes de severidad, no en esas cifras.

## Opciones consideradas

1. **Mantener los cuatro índices con el mismo peso.** *Ventaja:* no cambia el
   diseño. *Limitación:* las conclusiones de severidad con BAI y MIRBI quedan sin
   respaldo suficiente en lo leído.
2. **Mantener los cuatro y declarar exploratorias las clases de BAI y MIRBI.**
   *Ventaja:* conserva los resultados y acota las conclusiones. *Limitación:* la
   comparación principal de severidad se reduce a dos índices.
3. **Eliminar BAI y MIRBI.** *Ventaja:* simplifica el análisis. *Limitación:*
   pierde su evaluación en quemado / no quemado.

## Decisión

Se propone la opción 2:

1. Las conclusiones de **severidad** se basan solo en dNBR y RdNBR.
2. Las cuatro clases de BAI y MIRBI se calculan y se reportan como
   **exploratorias**, sin sustentar conclusiones sobre transferibilidad.
3. BAI y MIRBI se mantienen en el nivel **quemado / no quemado** del ADR-0020.
   Como no tienen cortes internacionales en el proyecto (ADR-0024), ahí solo se
   comparan las estrategias regional y ad hoc.

La decisión **no está vigente**: requiere la aprobación del usuario y del
profesor guía. Debe resolverse antes de evaluar contra EMSR859.

## Consecuencias

**Positivas**
- Las conclusiones de severidad se apoyan en los índices que tienen cortes
  publicados en el proyecto.
- No obliga a recalcular índices, umbrales ni mapas.

**Negativas**
- La comparación principal de severidad queda en dNBR y RdNBR.
- BAI y MIRBI no aportan a la comparación contra la estrategia internacional.

**Pendientes**
- Si se acepta: actualizar `CLAUDE.md` §3, los objetivos o el informe donde se
  declaren cuatro índices de severidad, y la presentación de las tablas.
- Antes de citar en la tesis, incorporar las referencias a Zotero. No se modificó
  ningún `.bib`.

## Referencias

- Chuvieco, E., Martín, M. P., & Palacios, A. (2002). *International Journal of
  Remote Sensing, 23*(23), 5103–5110. https://doi.org/10.1080/01431160210153129
- Güney, C. O., Mert, A., & Gülsoy, S. (2023). Assessing fire severity in
  Turkey's forest ecosystems using spectral indices from satellite images.
  *Journal of Forestry Research, 34*(6), 1747–1761.
  https://doi.org/10.1007/s11676-023-01620-7
- McCarley, T. R., Smith, A. M. S., Kolden, C. A., & Kreitler, J. (2018).
  Evaluating the Mid-Infrared Bi-spectral Index for improved assessment of
  low-severity fire effects in a conifer forest. *International Journal of
  Wildland Fire, 27*(6), 407–412. https://doi.org/10.1071/WF17137
- Schepers, L., Haest, B., Veraverbeke, S., Spanhove, T., Vanden Borre, J., &
  Goossens, R. (2014). Burned area detection and burn severity assessment of a
  heathland fire in Belgium using airborne imaging spectroscopy (APEX). *Remote
  Sensing, 6*(3), 1803–1826. https://doi.org/10.3390/rs6031803
- Trigg, S., & Flasse, S. (2001). *International Journal of Remote Sensing,
  22*(13), 2641–2647. https://doi.org/10.1080/01431160110053185
