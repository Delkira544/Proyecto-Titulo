# ADR-0024: Mapas de severidad del evento por estrategia

| Campo | Valor |
|---|---|
| **Estado** | Aceptado |
| **Fecha** | 2026-11-17 |
| **Origen** | HU-03.2, decisión del usuario |
| **Relacionado con** | ADR-0006, ADR-0020, ADR-0022, ADR-0023, OE3 |

## Contexto

HU-03.2 clasifica el evento de enero 2026 con tres estrategias: internacional,
regional calibrada y ad hoc. Los mapas deben compartir grilla y codificación.

## Decisión

1. **Codificación:** uint8, 0 = sin dato, 1 = sin quemar, 2 = baja, 3 = moderada, 4 = alta.
   Un valor igual a un corte pasa a la clase superior. Una banda por
   `{índice}__{estrategia}__{método}` en un GeoTIFF por AOI, con la grilla de los índices.
2. **Internacional:** solo dNBR (Key y Benson, 2006) y RdNBR (Miller y Thode, 2007);
   BAI y MIRBI no tienen cortes publicados y no se mapean con esta estrategia. Las 7 clases de
   Key y Benson se agrupan en 4 fusionando «moderada-baja» y «moderada-alta»: dNBR
   0,10 / 0,27 / 0,66 (escala [-1, 1]). RdNBR 69 / 316 / 641 se divide por 1000
   (numerador ×1000, raíz con NBR sin escalar). Miller y Thode calibraron para Sierra Nevada.
   *Actualización 2026-11-27:* valores contrastados con los textos originales (dNBR:
   Key y Benson, tabla LA-2, p. LA-38; RdNBR y su ecuación: Miller y Thode, tabla 4 y
   p. 73). El tercer corte de RdNBR se corrige de 640 a **641**: 640 es el límite
   superior de la clase moderada (316–640) y la clase alta empieza en ≥ 641.
3. **Regional:** mediana por corte de la etapa 09, Otsu y KDE por separado. Sin umbral
   (insuficiente, ausente, no finito o con orden roto) → «sin dato», registrado en el log y en
   el conteo (`sin_dato_umbral`). La inestabilidad no excluye.
4. **Ad hoc:** Otsu y KDE sobre el propio evento, por AOI, estrato e índice, con el mismo
   pretratamiento, semilla y parámetros que la etapa 07 y sin filtro de multimodalidad.
   Usa la zona de trabajo (EMSR859 ∩ Biobío), que incluye mucho terreno no quemado, a
   diferencia del perímetro CONAF de la calibración. KDE `no_alcanzado` → «sin dato».
5. **Estratos del evento:** se etiquetan con el SIT con el mismo código que la calibración.

## Consecuencias

- La comparabilidad ad hoc frente a regional se ve afectada por la distinta zona de referencia.
- RdNBR internacional depende de la conversión de escala; hay que verificarla.
- El estrato urbano queda sin mapa regional (datos insuficientes).

## Referencias

- Key, C. H., & Benson, N. C. (2006). Landscape assessment (LA). USDA RMRS-GTR-164-CD (`KeyBenson2006`).
- Miller, J. D., & Thode, A. E. (2007). Quantifying burn severity in a heterogeneous landscape
  with a relative version of the delta Normalized Burn Ratio (dNBR). *Remote Sensing of
  Environment, 109*(1), 66–80 (`MillerThode2007`).
