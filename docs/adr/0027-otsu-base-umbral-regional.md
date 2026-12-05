# ADR-0027: Usar Otsu como base de las conclusiones regionales y KDE como análisis de sensibilidad

| Campo | Valor |
|---|---|
| **Estado** | Aceptado |
| **Fecha** | 2026-11-28 |
| **Origen** | Análisis exploratorio de estabilidad de la calibración; aprobado por el usuario. Validación del profesor guía **pendiente** |
| **Relacionado con** | OE2, ADR-0006, ADR-0012, ADR-0016, ADR-0022, ADR-0023, ADR-0024, ADR-0025, ADR-0026 |

## Contexto

El ADR-0006 aplica Otsu multinivel y mínimos de KDE en paralelo, y dejó pendiente
qué método alimenta la estrategia regional si divergen (también el ADR-0022). El
ADR-0023 consolida cada método por separado.

La etapa 07 calcula el KDE sobre una submuestra de 20 000 píxeles. Busca el ancho
de banda, partiendo de la regla de Silverman (1986), que deja exactamente tres
mínimos. Otsu usa todos los píxeles de cada combinación (tras el mismo recorte
por percentiles) y no usa azar. La semilla fija permite repetir el KDE, pero no
asegura que su resultado sea estable.

La evaluación contra EMSR859 **no se ha ejecutado**.

## Evidencia

Análisis exploratorio del 2026-11-28, fuera del flujo, solo con calibración. No
se leyó la referencia de EMSR859 ni se compararon los métodos con los cortes
internacionales. El «cambio» de un umbral regional es la diferencia entre su
mayor y menor valor entre repeticiones, dividida por su mediana. Las cifras son
de los 24 cortes de forestal y «otras» salvo que se indique.

### 1. La semilla cambia los umbrales KDE

Con 20 semillas y el cálculo del flujo, el cambio superó el 10 % en 16 de 24
cortes. Ejemplo: forestal, dNBR, corte 2, entre 0,376 y 0,710 (semilla del
proyecto: 0,530). Con la semilla del proyecto se reprodujeron las 306 filas KDE
del flujo usadas como control.

### 2. Más píxeles o varias semillas no bastan

Los criterios se fijaron antes de ver los resultados de esta comparación. Cortes
con cambio mayor que 10 %:

| Prueba | KDE actual | KDE 100 000 | KDE todos | KDE consenso de 20 | Otsu |
|---|---|---|---|---|---|
| Semilla, 5 repeticiones | 11 (7 a 14 entre grupos) | 2 | 0 (sin azar) | 6 (un grupo) | sin azar |
| Rejilla 512 → 1024 | 0 | 0 | 0 | 0 | no se probó |
| Factores 33 → 65 | 1 | 3 | 2 | 0 | no aplica |
| 90 % de los píxeles, 10 repeticiones | 20 | 21 | 21 | 19 | 0 |
| Cambio mediano con 90 % | 18,2 % | 15,7 % | 15,8 % | 15,0 % | 0,8 % |
| Cambio máximo con 90 % | 74,0 % | 101,5 % | 69,9 % | 58,5 % | 4,3 % |

Más píxeles o el consenso reducen el efecto de la semilla. **Ninguna variante KDE
probada fue estable al usar el 90 % de los píxeles.** La explicación probable es
que la regla de exigir tres mínimos responde mucho a cambios pequeños; ese
componente no se aisló.

### 3. Cobertura y estabilidad entre incendios (flujo oficial)

A diferencia de los puntos 1 y 2, estas cifras salen del flujo
(`umbrales_por_incendio.csv` y `umbral_regional_por_corte.csv`).

**Cobertura.** De 102 combinaciones de incendio, índice y estrato, Otsu entregó
los tres cortes (cuatro clases) en **102** y KDE en **74**; en 28 no alcanzó tres
mínimos. Que Otsu entregue cortes **no demuestra que existan cuatro grupos**:
divide la distribución en las clases que se le piden. La prueba de
multimodalidad previa (ADR-0009) tampoco establece que sean cuatro.

**Estabilidad entre incendios.** Con el criterio del ADR-0023 (CV ≤ 0,20,
PROVISORIO), en los 24 cortes regionales de forestal y «otras»:

| Método | Forestal: estables / inestables | «Otras»: estables / inestables | Total |
|---|---|---|---|
| Otsu | 8 / 4 | 6 / 6 | **14 / 10** |
| KDE | 3 / 9 | 6 / 6 | **9 / 15** |

En urbano, los tres cortes de cada método quedan «insuficientes». KDE calcula su
CV solo con los incendios en que alcanzó los tres mínimos, así que los dos
métodos no siempre resumen el mismo conjunto de incendios.

**Alcance de «estable».** La ventaja amplia de Otsu corresponde a la prueba de
usar el 90 % de los píxeles (punto 2). Entre incendios, **10 de sus 24 cortes
siguen siendo inestables**. Basar las conclusiones en Otsu no convierte sus
umbrales regionales en estables.

### Reproducción en el flujo (2026-12-02)

La etapa 16 ([ADR-0030](0030-estabilidad-umbrales-semilla-y-datos.md)) repite las
dos pruebas centrales con el cálculo de la etapa 07 y sin KDE agrupado. Se
ejecutó el 2026-12-02 desde el commit `629e0c8` sin cambios pendientes
(`results/processed/tablas/estabilidad_metadatos.json`); la semilla 0 reproduce el
umbral regional del flujo (diferencia máxima 3 × 10⁻¹⁴). Tablas:
`results/tables/estabilidad_semilla.csv`, `estabilidad_datos.csv` y
`estabilidad_resumen.csv`. Cortes con cambio relativo mayor que 10 %, en los 24
cortes de forestal y «otras»:

| Prueba | KDE (flujo) | Otsu (flujo) | Cifra exploratoria |
|---|---|---|---|
| Semilla, 20 semillas | **16** de 24 | sin azar | 16 de 24 |
| 90 % de los píxeles, 10 repeticiones | **19** de 24 | **0** de 24 | 20 (KDE) y 0 (Otsu) |
| Cambio mediano con 90 % | 23,2 % | 1,0 % | 18,2 % y 0,8 % |
| Cambio máximo con 90 % | 78,8 % | 4,3 % | 74,0 % y 4,3 % |

- **Las cifras coinciden en lo esencial:** misma cuenta de cortes sensibles a la
  semilla (el ejemplo forestal, dNBR, corte 2 vuelve a dar 0,376 a 0,710) y Otsu
  sigue sin superar el 10 % con el 90 % de los píxeles. Las diferencias en KDE
  (19 frente a 20, mediana 23,2 frente a 18,2 %) se deben a otras submuestras y
  al KDE exacto en lugar del agrupado.
- **Urbano:** solo hay datos de dNBR, de un incendio por corte. Con el 90 % de los
  píxeles, los tres cortes de Otsu cambian entre 14,8 y 24,0 % y dos de los tres
  de KDE superan el 10 %: la ventaja de Otsu **no se observa en ese estrato**.
- **La decisión no cambia.** Estas pruebas no se usaron para ajustar parámetros.

## Opciones consideradas

1. **Mantener ambos con el mismo peso.** *Ventaja:* no cambia el diseño.
   *Limitación:* no resuelve qué sostiene las conclusiones cuando divergen.
2. **Calcular y reportar ambos, con Otsu como base de las conclusiones
   regionales.** *Ventaja:* apoya las conclusiones en el método más estable en la
   prueba y mantiene visible la dependencia del método. *Limitación:* la
   prioridad se apoya en estabilidad, no en exactitud.
3. **Eliminar KDE.** *Ventaja:* simplifica. *Limitación:* oculta la sensibilidad
   al método y contradice el ADR-0006.
4. **Cambiar el KDE a todos los píxeles o a un consenso de semillas.**
   *Ventaja:* reduce o elimina el efecto de la semilla. *Limitación:* no resolvió
   la inestabilidad ante cambios en los píxeles.

## Decisión

Se adopta la opción 2:

1. **Se siguen calculando y reportando Otsu y KDE.**
2. Las conclusiones de la estrategia **regional** se basan en **Otsu**.
3. **KDE es el análisis de sensibilidad:** muestra cuánto dependen los resultados
   del método. Se reportan también sus discrepancias y casos sin tres mínimos,
   aunque contradigan a Otsu.
4. La estrategia **internacional** no cambia. Este ADR **no decide nada para la
   ad hoc**, cuya estabilidad no se probó.

El cálculo KDE del flujo (muestra, semilla y búsqueda del ancho de banda) no se
modifica. La semilla no se cambia para obtener un valor preferido.

### Por qué

- Otsu fue mucho más estable ante la misma perturbación de los datos y no depende
  de una semilla.
- En el flujo entregó cortes en todas las combinaciones y tuvo más cortes estables
  entre incendios (14 frente a 9 de 24), aunque esto no lo vuelve estable en
  todos.
- Mantener KDE evita ocultar que el resultado depende del método.
- La decisión se toma con datos de calibración y **antes** de evaluar contra
  EMSR859, así que la referencia independiente no influyó en ella.

**Sobre la regla anterior:** `CLAUDE.md` §3 pedía no elegir un método sobre otro
de antemano. La prioridad no se fijó de antemano: se decidió después de observar
la inestabilidad en la calibración. Es una decisión **posterior** a esos
resultados: Otsu entró en la prueba del 90 % como referencia, y la regla para dar
prioridad a un método no estaba registrada antes. Se declara así. Después de ver
EMSR859 no se cambia el método base.

## Consecuencias

**Positivas**
- Resuelve el pendiente de los ADR-0006 y ADR-0022 sobre la estrategia regional.
- No obliga a recalcular umbrales ni mapas.

**Negativas y límites**
- **Estable no significa exacto.** No se sabe qué método clasifica mejor.
- En el estrato **urbano**, tres cortes de dNBR de Otsu cambiaron entre **15,7 y
  23,8 %** en la prueba del 90 %. La ventaja observada no se extiende a ese
  estrato.
- Quitar píxeles al azar probablemente subestima la variación real, porque los
  píxeles vecinos se parecen. No sustituye al análisis entre incendios del
  ADR-0023 (CV y validación dejando un incendio fuera), que mide otra fuente de
  variación. El CV vigente está en el punto 3; la validación dejando un incendio
  fuera no se volvió a analizar para esta decisión.
- Con Otsu como base, 10 de 24 cortes regionales siguen marcados como inestables
  entre incendios y las conclusiones deben declararlo.
- Se probaron variantes de **una misma regla** de KDE, no otras reglas.
- Fueron 10 repeticiones; el consenso tuvo un solo grupo en la prueba de semilla.
- La comparación usó un KDE agrupado en 4096 intervalos. Coincidió en 212 de 222
  cortes comparados (menos de medio paso de rejilla), con una diferencia máxima
  de 2 pasos. Una combinación al límite (bio2022-006, forestal, dNBR) alcanzó
  tres mínimos solo con el cálculo agrupado y movió un corte regional hasta 15 %.
- Las pruebas **centrales** de los puntos 1 y 2 (semilla y 90 % de los píxeles,
  con el KDE y Otsu del flujo) ya se reproducen dentro del flujo, ver «Reproducción
  en el flujo». Las **variantes** de KDE (100 000 píxeles, todos los píxeles,
  consenso de 20 semillas, rejilla y factores) siguen solo en
  `docs/verificaciones/exploratorio/`, que Git ignora, y no se reproducen desde un
  clon.

**Pendientes**
- Validación del profesor guía. Si no la aprueba, se revisa antes de evaluar
  contra EMSR859.
- ~~Incorporar la prueba de estabilidad al flujo de Snakemake~~ Hecho para las
  pruebas centrales (etapa 16, ADR-0030). Las variantes de KDE no se incorporaron:
  no cambian ningún umbral.
- Al fijar el margen y las comparaciones (ADR-0016), usar Otsu como resultado
  regional principal.

## Trazabilidad local

En `docs/verificaciones/` (no versionado):
`verificacion-decisiones-indices.md` y, en `exploratorio/`,
`ruido_semilla_kde.py`, `kde_alternativas.py`, `kde_igualar_repeticiones.py`,
`graficas_estabilidad.py`, las tablas `kde_alternativas_*.csv` y las figuras.

## Referencias

Respaldan los métodos, no la prioridad de uno sobre otro; esta se apoya en la
evidencia propia descrita arriba.

- Otsu, N. (1979). *IEEE Transactions on Systems, Man, and Cybernetics*, 9(1),
  62–66. https://doi.org/10.1109/TSMC.1979.4310076 (`Otsu1979`).
- Silverman, B. W. (1986). *Density Estimation for Statistics and Data
  Analysis*. Chapman and Hall (`Silverman1986`).
