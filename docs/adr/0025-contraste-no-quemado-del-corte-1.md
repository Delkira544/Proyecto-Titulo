# ADR-0025: Zona de cálculo, contraste del corte 1 con lo no quemado y Otsu de 2 clases

| Campo | Valor |
|---|---|
| **Estado** | Aceptado |
| **Fecha** | 2026-11-27 |
| **Origen** | Análisis exploratorio tras HU-03.2, decisión del usuario |
| **Relacionado con** | ADR-0010, ADR-0016, ADR-0020, ADR-0022, ADR-0023 |

## Contexto

Se evaluó, de forma exploratoria (fuera del pipeline, sin salidas versionadas), si
sumar la zona «fuera» (buffer del perímetro) mejora los cortes de Otsu, y si Otsu
de 2 clases sirve como corte quemado / no quemado. En 79 combinaciones de
calibración, sumar la zona «fuera» bajó los cortes (dNBR, corte 1: 0,22 a 0,13–0,15)
sin mejorar la estabilidad; en algunos casos el coeficiente de variación empeoró
mucho. Otsu de 2 clases quedó en dNBR 0,34–0,46 según zona y estrato, por encima de
la media + 2 desviaciones de la zona «fuera».

## Decisión

1. **Zona de cálculo:** se mantiene solo «dentro» (`multimodalidad.zona`).
2. **Contraste independiente:** la regla `contrast_unburned_cut` reporta, por
   incendio, estrato e índice de calibración, la media + 2 desviaciones de la zona
   «fuera» (Key y Benson, 2006) junto al corte 1 de cada método y del
   internacional. **No fija ni ajusta ningún umbral.** No se calcula para el evento:
   definir allí lo no quemado exigiría la referencia o un buffer de la AOI, que no
   es un perímetro de incendio.
3. **Otsu de 2 clases** no se usa como corte quemado / no quemado. El ADR-0020 no
   cambia: ese límite es el corte 1 de las 4 clases.
4. **EMSR859** evalúa el corte 1 de cada estrategia según el ADR-0020. Tras ver el
   resultado no se ajusta ningún umbral ni parámetro. La evaluación **no se ha
   ejecutado**: antes deben fijarse el margen Δ (ADR-0016, aún «Propuesto») y el
   tamaño y asignación de la muestra (ADR-0013), y verificarse los cortes
   internacionales (ADR-0024).

## Consecuencias

- La zona «fuera» puede contener área quemada, y el buffer (`indices_export.buffer_m`)
  condiciona el contraste.
- Muchos incendios tienen menos píxeles no quemados que los recomendados por Key y
  Benson (5000); la tabla resumen lo cuenta.
- Key y Benson desarrollaron el criterio con Landsat; su uso con Sentinel-2 y con
  índices distintos de dNBR no está validado en ese documento.

## Referencias

- Key, C. H., & Benson, N. C. (2006). Landscape assessment (LA): Sampling and
  analysis methods. USDA Forest Service RMRS-GTR-164-CD (`KeyBenson2006`).
- Otsu, N. (1979). *IEEE Transactions on Systems, Man, and Cybernetics*, 9(1), 62–66.
