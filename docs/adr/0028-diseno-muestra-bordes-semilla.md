# ADR-0028: Determinar el tamaño de muestra, la exclusión de bordes y la semilla con reglas fijadas antes de evaluar

| Campo | Valor |
|---|---|
| **Estado** | Aceptado. Aprobado completo por el usuario el 2026-11-30; validación del profesor guía **pendiente** |
| **Fecha** | 2026-11-30 |
| **Origen** | HU-04.2 |
| **Relacionado con** | RF-13, RF-16, ADR-0013, ADR-0014, ADR-0015, ADR-0016, ADR-0020, ADR-0027 |

## Contexto

La HU-04.2 pide al menos 50 puntos por clase, un buffer de exclusión en los
bordes y una semilla fija. Ninguno está definido: no se dice qué es «clase», qué
borde se excluye ni cómo se usa la semilla, y el ADR-0013 deja pendientes el
tamaño y el reparto. La evaluación contra EMSR859 **no se ha ejecutado**.

Las cifras de las secciones 1 a 5 se calcularon fuera del flujo, **solo con
mapas y estratos**, después del commit que fija Δ (`f6124fb`). Después, con
autorización del usuario, se leyó la geometría de referencia solo para el diseño
(**sección 6**, que corrige las cifras provisionales y el argumento del
buffer).

## Mapas y comparaciones principales

Aprobados por el usuario el 2026-11-30:

- **Mapas principales:** dNBR y RdNBR; internacional, regional con Otsu
  (ADR-0027) y ad hoc con Otsu.
- **Comparaciones:** regional frente a internacional y frente a ad hoc, en cada
  índice (4), con las tres AOI juntas.
- **Marco común:** píxeles de la zona de trabajo con catastro y con clase en los
  seis mapas.

Las 4 comparaciones forman la **familia** de la corrección de Holm. Los demás
índices, KDE y los cortes por AOI o estrato no entran en esa familia y no
sustentan decisiones de superioridad o equivalencia. Si la selección cambiara, se
justifica, se recalcula con el mismo algoritmo y se declara que las
discrepancias entre mapas ya se conocían: se calcularon **antes** de esta
aprobación.

Razones que no dependen de las discrepancias: dNBR y RdNBR son los índices con
cortes internacionales en el proyecto (ADR-0024), y usar Otsu en la ad hoc
compara el mismo algoritmo que la regional (ADR-0027). La estabilidad de la ad
hoc no se probó. Esto no aprueba el ADR-0026.

**Consecuencia del marco común:** queda fuera el 6,0 % de la zona. Todo el
estrato **urbano** (104 487 píxeles, unas 4 179 ha), porque la regional no tiene
umbral urbano; 847 píxeles sin catastro, y el 0,8–0,9 % de forestal y «otras».
La comparación principal **no cubre lo urbano**, que es parte relevante del
evento. Debe declararse.

## Decisión

### Resumen de los valores vigentes

| Elemento | Valor |
|---|---|
| Clase y mínimo | ≥ 50 puntos esperados (menos 3 desviaciones) por clase de cada mapa y AOI |
| Mínimo por estrato interior | 50 |
| Precisión | Δ = 0,05; IC 95 %; Holm con 4 comparaciones; potencia 80 % con d\* = 0,02 |
| Buffer | 1 píxel; sensibilidad con 0 y 2 |
| Muestra | **3 192 interiores + 318 de borde = 3 510** (sección 6) |
| Semilla | 20260101, derivada por estrato |

El flujo debe recalcular el tamaño con la misma regla (sección 4) y reproducir
estas cifras; si no coincide, se documenta la causa **antes** de etiquetar. Las
cifras de las secciones 2 y 2 bis (1 363, 1 361 a 3 800 y 2 950) son **pasos
previos** calculados sin excluir bordes.

### 1. «Clase» y mínimo de 50

«Clase» es la **clase de cada mapa** (quemado / no quemado), que es la base de la
exactitud de usuario. Criterio C1: en **cada AOI**, cada mapa principal y cada
clase, los puntos esperados menos 3 desviaciones estándar son al menos 50.

- Se exige por AOI porque la HU pide resultados por AOI.
- La clase de **referencia** (para la exactitud del productor) no se conoce antes
  de etiquetar: **no se garantiza**. Se reporta cuántos puntos quedan y, si son
  menos de 50, la cifra se marca como de baja precisión.
- **Origen del 50:** Olofsson et al. (2014, sección 5.1.2) sugieren 50 a 100
  unidades en estratos de **clases de cambio del mapa**; aquí se usa por
  **analogía**, sobre clases de mapa que no son estratos. Para dimensionar la
  precisión: con 50 puntos y el caso más desfavorable (proporción 0,5,
  muestreo simple), el intervalo del 95 % es de unos ±14 puntos; con 100, ±10.
  Es una guía, no el intervalo estratificado que se obtendrá.
- El «menos 3 desviaciones» es un margen elegido para que el mínimo no dependa de
  la suerte del sorteo. Es criterio propio.

### 2. Tamaño y reparto

Estratos AOI × uso (ADR-0013). Se busca el **menor total** tal que:

- cada AOI reciba el mayor entre su parte proporcional al área y su mínimo
  para C1; dentro de la AOI, reparto proporcional por uso, con **al menos 50 por
  estrato** (criterio propio, por analogía);
- se cumpla C1; y
- **C2:** en las 4 comparaciones, el error estándar de la diferencia pareada no
  supere EE = Δ / (z₁₋₀,₀₂₅/₄ + z₀,₉₀) = 0,01323. Corresponde a Δ = 0,05, IC del
  95 %, el paso más exigente de Holm con 4 pruebas y potencia 80 % si la
  diferencia real es 0.

Con diferencia real 0, EE² = Σ W_h² ψ_h / n_h, con ψ_h la proporción en que
discrepan los dos mapas en el estrato. Los estimadores son de Stehman (2014, ec.
3 y 25); **usarlos sobre la diferencia pareada y despejar el tamaño es
aplicación y deducción propias**. La varianza con un estrato coincide con Foody
(2009, ec. 11) salvo n/(n − 1). La fórmula del tamaño sigue `[POR VERIFICAR]` en
una fuente.

**Resultado provisional (marco completo, antes de excluir bordes):**

| AOI | Uso | Píxeles | Puntos |
|---|---|---|---|
| 01 | forestal | 363 116 | 355 |
| 01 | otras | 276 566 | 271 |
| 03 | forestal | 169 501 | 193 |
| 03 | otras | 75 439 | 86 |
| 04 | forestal | 814 644 | 368 |
| 04 | otras | 199 909 | 90 |
| **Total** | | 1 899 175 | **1 363** |

Mínimos por AOI para C1: 626 (AOI01), 279 (AOI03) y 163 (AOI04). Los fija la
clase quemada de dNBR regional en AOI01 y AOI03.

| Comparación | ψ en el marco |
|---|---|
| dNBR, regional frente a internacional | 7,1 % |
| dNBR, regional frente a ad hoc | 12,8 % |
| RdNBR, regional frente a internacional | 12,5 % |
| RdNBR, regional frente a ad hoc | **29,5 %** (fija C2) |

**Esto reemplaza la propuesta anterior de 1 200 puntos**, que suponía ψ ≤ 20 %.

**Control por simulación** (100 000 repeticiones, diferencia real 0): potencia
1,000; 0,997; 0,980 y **0,797**, en el orden de la tabla.

**Límite de potencia:** en RdNBR regional frente a ad hoc, si la diferencia real
es 0,01 la potencia baja a **0,68**, y si es 0,02, a **0,41**. No demostrar
equivalencia no demostrará que los métodos difieren.

### 2 bis. Cómo se fija el límite de precisión (revisión de fuentes, 2026-11-30)

**Qué dicen las fuentes leídas**

| Tema | Fuente | Qué dice (paráfrasis) |
|---|---|---|
| Quién y cuándo fija el margen | Foody (2009, pp. 1659–1660) | Quien analiza define al inicio α, potencia y diferencia mínima con importancia; depende de la tarea. |
| Margen | Walker y Nowacki (2011, «Equivalence margin») | Es el paso crítico; se justifica con evidencia y juicio del área, y se fija **antes de registrar los datos**. |
| Intervalo | Walker y Nowacki (2011, «Procedure») | Con dos pruebas unilaterales a nivel α, el intervalo es de (1 − 2α): **90 % para α = 0,05**. |
| Tamaño y potencia | Walker y Nowacki (2011, «Sample size», tabla 2) | El tamaño depende del margen; su ejemplo usa potencia 0,80 y una **diferencia real distinta de cero**. |
| Margen y tamaño | FDA (2016), *Non-Inferiority Clinical Trials* | El margen se especifica antes; el juicio sobre él puede considerar si el tamaño es practicable; el tamaño depende del margen, la varianza y el efecto real supuesto. Para equivalencia, el margen se justifica por adelantado. |
| Error | FDA (2016, sección III) | Usa el límite de un intervalo bilateral del 95 %, que equivale a α = 0,025 unilateral. |
| Exigencia externa | Heil y Pettinari (2021), URD de Fire_cci v7.2 | Cita el requisito de GCOS-200: errores de **comisión y omisión de 15 %** frente a referencia de 30 m, para productos **globales** de área quemada; indica que ninguno lo cumplía. |

Walker y Nowacki y la FDA son de **ensayos clínicos**: apoyan el método
estadístico **por analogía**, no un valor para mapas. Ninguna fuente leída fija
Δ, la potencia ni la diferencia supuesta para este caso. Como control, la
fórmula normal con diferencia real distinta de cero reproduce la tabla 2 de
Walker y Nowacki (muestras **independientes**) con menos de 0,3 % de error.

**Formas de fijar un límite**

1. **Juicio de importancia práctica**, declarado antes (Foody; Walker y
   Nowacki; FDA para M2). Es la usada para Δ (ADR-0016).
2. **Fracción de un efecto conocido** (márgenes M1 y M2 de la FDA). Requiere
   evidencia previa del efecto; aquí no se tiene un análogo. No se usa.
3. **Requisito externo de exactitud** (GCOS, 15 %). Es un límite sobre el error
   **de un producto**, no sobre la diferencia entre dos métodos: **no sirve
   como Δ**. Podría reportarse como referencia descriptiva, aclarando que fue
   definido para productos globales.
4. **Precisión buscada**: medio ancho del intervalo.
5. **Potencia con una diferencia supuesta d\***.

**Dos límites que conviene declarar**

- **Precisión** (no depende de suponer d\*; usa ψ de los mapas): con 1 363
  puntos, en la comparación más exigente el error estándar es 1,32 puntos. El
  medio intervalo es ±3,30 en el paso más exigente de Holm (±2,59 sin ajuste).
  La equivalencia solo podrá declararse si la diferencia observada es menor que
  **1,70 puntos** (2,41 sin ajuste). Aproximación: usa el error esperado.
- **Potencia:** probabilidad de declarar equivalencia si la diferencia real es
  d\*.

**Tamaño interior según d\*** (comparación más exigente; comprobado por
simulación; la fórmula pareada sigue sin fuente directa):

| Potencia | d\* = 0 | d\* = 1 punto | d\* = 2 puntos |
|---|---|---|---|
| 80 % | 1 361 | 1 681 | 2 950 |
| 90 % | 1 640 | 2 135 | 3 800 |

(El 1 361 difiere en 2 del 1 363 del algoritmo por el redondeo al escalar.)

**Aprobado:** potencia **80 %** y **d\* = 2 puntos**. La estimación previa era de
unos 2 950 puntos interiores; el valor con bordes excluidos está en la
sección 6.

- 80 % es el valor del ejemplo de Walker y Nowacki; **d\* = 2 es criterio
  propio**.
- Así la potencia es de al menos 80 % para diferencias reales de hasta 2 puntos
  (40 % de Δ), bajo los supuestos del cálculo (en la simulación, 97 % con 1
  punto). Con 1 363 caía a 41 % con 2 puntos.
- El costo adicional de etiquetar es bajo porque EMSR859 etiqueta sin
  fotointerpretación.
- Más puntos **no cambian Δ ni el nivel de error**. Tampoco reducen el error de
  la referencia ni permiten generalizar a otros incendios.
- Se aplicaría como C2 con EE² = Σ W_h² (ψ_h − d\*²)/n_h y objetivo
  (Δ − d\*) / (z₁₋₀,₀₂₅/₄ + z₀,₈₀), aumentando el reparto del algoritmo por un
  factor común para conservar C1. **Esta forma reemplaza a la C2 de la
  sección 2**: el reparto base se calcula con d\* = 0 y se multiplica por el
  factor máximo entre las 4 comparaciones, redondeando hacia arriba. La potencia
  simulada mínima aceptada es 0,79 (criterio G5).

**Correcciones que esta revisión sugiere para el ADR-0016 (no aplicadas):**

- La relación entre α = 0,05 y el intervalo del 90 % ya tiene fuente (Walker y
  Nowacki), no es solo deducción propia.
- El ADR-0016 dice que agregar puntos cercanos puede aportar menos información.
  En inferencia basada en el diseño (marco de Stehman, 2014), la varianza de un
  muestreo aleatorio de la población fija no exige independencia espacial; esa
  frase debería revisarse. Es razonamiento propio sobre ese marco.

### 3. Buffer de exclusión en bordes

- **Qué borde:** el límite entre quemado y no quemado de la **referencia**, ya
  llevada a la grilla con la regla del más del 50 % (ADR-0014). Los bordes de los
  mapas no sirven: difieren entre estrategias y cada una se evaluaría sobre
  píxeles distintos. El límite exterior de la zona de trabajo no es un borde de
  clase.
- **Regla:** es borde un píxel cuya ventana de 3 × 3 contiene las dos clases
  (ancho 1, función `class_border` con
  `indices_export.exclusion_borde_px = 1`). La máscara es la misma para todo.
- **Por qué 1 píxel (argumento geométrico propio):** en un píxel de 20 m, la
  media diagonal es 14,14 m. Los metadatos de EMSR859 declaran un RMSE de 2,5 m
  (AOI01 y AOI03) y 3,0 m (AOI04). La suma, hasta 17,14 m, es menor que el avance
  mínimo de un vecino de la ventana hacia un borde recto, 20,00 m (comprobado
  numéricamente). Así, un borde **recto** a esa distancia del centro deja algún
  vecino al otro lado.
- **Verificado con la geometría (sección 6):** en límites reales, 1 píxel excluye
  el 91,3 % de los píxeles posiblemente mixtos; el argumento de borde recto no
  asegura la cobertura total.
- **No cubre:** errores mayores que el RMSE (es un promedio cuadrático, no un
  máximo), la geolocalización de Sentinel-2 (no verificada), ni formas curvas o
  más delgadas que un píxel.
- **Resultado principal con exclusión** (decisión vinculante del proyecto) y
  **sensibilidad sin exclusión**, con el porcentaje de superficie excluida. El
  principal describe solo píxeles **fuera de bordes**; es esperable que sea más
  favorable (razonamiento propio). En lo buscado en Olofsson et al. no apareció
  una recomendación de excluir bordes ni de un ancho.

### 4. Orden de cálculo al evaluar

1. El código crea la máscara de borde desde la referencia. No compara nada.
2. Estratos: AOI × uso × (interior / borde).
3. Con los **mapas** en el interior recalcula proporciones de clase y ψ, y aplica
   el algoritmo del punto 2. Ese es el tamaño interior final; puede diferir de
   1 363.
4. Cada estrato de borde recibe la **misma fracción de muestreo** que su par
   interior; se usa solo en la sensibilidad sin exclusión.
5. Se sortea, se guarda la muestra con su suma `sha256` y **después** se
   etiqueta.

Si C1 no puede cumplirse (una clase demasiado pequeña), se muestrean todos los
píxeles disponibles o se declara el incumplimiento; no se cambian criterios. No
se agregan puntos después de ver resultados.

Dividir por borde modifica el ADR-0013, que define estratos independientes de
cualquier clasificación: el borde se deriva de la geometría de la referencia.
Stehman (2014) permite estratos distintos de las clases del mapa si el análisis
usa los pesos del diseño.

### 5. Semilla

- **Valor:** la semilla general `semilla_aleatoria` (20260101). Su número no
  tiene un «valor correcto»: lo que importa es **fijarlo antes y no cambiarlo**
  para obtener otra muestra.
- **Uso:** una semilla derivada por estrato con
  `seed_for(semilla, "muestreo_validacion", aoi, uso, interior|borde)`
  (función existente y probada para estabilidad), sorteo sin reemplazo sobre los
  píxeles en orden de fila y columna.
- **Comprobación:** prueba automática de que dos ejecuciones dan la misma
  muestra. Se registran semilla, versión de NumPy (fijada en `uv.lock`) y
  `sha256`.
- Solo se vuelve a sortear si hay un error de programación, documentado.

### 6. Verificación con la geometría de referencia (2026-11-30)

**Condiciones.** El usuario autorizó leer la geometría. Los criterios G1–G6 se
escribieron antes; a las 15:07:42 (−03) se registraron las sumas `sha256` del
script y de este ADR en `exploratorio/preregistro_geometria.txt` (registro
**local**, no es un respaldo externo). Se probó el código con datos sintéticos.
**No se cruzó ningún mapa con la referencia** ni se calculó exactitud. No se
imprimió ni guardó la proporción quemada de la referencia; de ella solo se
informó G6 («cumple» o no). Desde ahora **la geometría ya no está sin leer**.

| Criterio | Resultado |
|---|---|
| G1, CRS y geometrías | Cumple: EPSG:32719, 3 entidades, ninguna inválida |
| G3, buffer de 1 píxel excluye ≥ 95 % de los píxeles posiblemente mixtos | **No cumple: 91,3 %** |
| G5, muestra factible y potencia ≥ 0,79 | Cumple (también con 2 píxeles) |
| G6, ≥ 50 puntos esperados de cada clase de referencia por AOI | Cumple |

«Posiblemente mixto»: píxel tocado por el límite ensanchado 3 m (el mayor RMSE
declarado). Es una definición exigente y propia.

**Cobertura por ancho:**

| AOI | 1 píxel | 2 píxeles | Zona excluida: 1 / 2 píxeles |
|---|---|---|---|
| 01 | 99,3 % | 99,9 % | 5,9 % / 9,5 % |
| 03 | 93,5 % | 97,9 % | 11,2 % / 18,5 % |
| 04 | 89,4 % | 95,6 % | 15,1 % / 24,3 % |
| Total | **91,3 %** | **96,5 %** | 11,6 % / 18,8 % |

Con 1 píxel, el 24,9 % de lo excluido no era posiblemente mixto. Del marco de
muestreo, el borde de 1 píxel quita el 12,0 % y el de 2 píxeles el 19,3 %.

**El argumento geométrico de la sección 3 no basta:** vale para un borde recto,
y en los límites reales el ancho de 1 píxel deja sin excluir el 8,7 % de los
píxeles posiblemente mixtos (10,6 % en AOI04). Es esperable que se deba a
curvas y formas finas; no se aisló la causa.

**Tamaño recalculado en el interior** (potencia 80 %, d\* = 2 puntos):

| Ancho | Interior | Borde (sensibilidad) | Total | Potencia simulada mínima con d\* = 2 |
|---|---|---|---|---|
| 1 píxel | 3 192 | 318 | 3 510 | 0,796 |
| 2 píxeles | 3 489 | 571 | 4 060 | 0,799 |

(Mínimos de C1 con 1 píxel: 888, 318 y 205 en AOI01, 03 y 04.) La potencia
queda apenas bajo 0,80; se aceptó el umbral 0,79 fijado en G5 por el error de
simulación y redondeo. **Estas cifras reemplazan los 1 363 y 2 950 puntos.**

Reparto con 1 píxel (interior / borde): AOI01 forestal 1 066 / 94, otras
855 / 29; AOI03 forestal 472 / 62, otras 217 / 21; AOI04 forestal 465 / 92,
otras 117 / 20.

**Efecto de excluir bordes, en la literatura leída:** Ren et al. (2018)
evaluaron GlobeLand30 (cobertura de suelo, **no área quemada**) con y sin un
buffer de 2 píxeles entre clases: la exactitud global pasó de 74,51 a 83,56 % y
de 66,75 a 78,12 % (9 y 11 puntos más). No es trasladable en magnitud, pero
muestra que la exclusión puede mover la exactitud **más que Δ**. Refuerza
reportar siempre el resultado sin exclusión.

**Decisión sobre el ancho (usuario, 2026-11-30): mantener 1 píxel.**

- **Principal:** excluir el borde de **1 píxel** (20 m).
- **Sensibilidad:** reportar también **sin exclusión (0)** y con **2 píxeles**,
  con la superficie excluida en cada caso. El interior de 2 píxeles está
  contenido en el de 1, así que sale de la misma muestra como dominio (Stehman,
  2014, razón combinada), con menor precisión, que debe reportarse.
- **Por qué:** respeta la decisión vinculante de `CLAUDE.md` §3 (ancho de
  píxel), excluye menos superficie (12,0 % frente a 19,3 % del marco) y requiere
  menos puntos. Ren et al. (2018) muestran en otro tipo de mapa que excluir
  bordes puede subir mucho la exactitud.
- **Lo que debe declararse:** 1 píxel **no cumplió G3** (91,3 % frente al 95 %
  fijado antes de leer la geometría; 89,4 % en AOI04). La decisión se tomó
  **después** de ver ese resultado; el criterio no se modificó.
- **Alternativa descartada:** 2 píxeles como principal. Cumple G3 (96,5 %),
  pero exige cambiar la decisión vinculante, excluye más y pide más puntos
  (4 060 frente a 3 510).
- El ancho principal no se cambia después de conocer las exactitudes. Falta la
  validación del profesor guía.

**Revisión de fuentes por valor:**

| Valor | Respaldo hallado |
|---|---|
| Δ = 0,05 | Método (fijarlo antes: Foody; Walker y Nowacki; FDA). **Número sin fuente** |
| Potencia 80 % | Solo como ejemplo en Walker y Nowacki. Cohen (1992) no se pudo leer |
| d\* = 2 puntos | **Sin fuente.** Las fuentes piden declarar el efecto supuesto |
| 50 por clase | Analogía con Olofsson et al. |
| Ancho del buffer | Sin recomendación hallada para área quemada; prueba G3 propia |

Padilla et al. (2017), sobre estratificación y reparto en validación de área
quemada, **no se pudo leer** (rechazo del repositorio).

### 7. Implementación (2026-11-30)

Etapa 12 del flujo (`workflow/rules/12_muestreo.smk`, `src/burnsev/sampling.py`,
`tests/test_sampling.py`), en tres reglas: `build_sampling_domain` (única que lee
la referencia; no guarda etiquetas), `plan_validation_sample` (mapas) y
`draw_validation_sample` (dominios y reparto).

- El flujo **reprodujo** el reparto de la sección 6: 3 192 interiores y 318 de
  borde en los mismos estratos; mínimos C1 de 888, 318 y 205; base 1 475 y factor
  2,162. Potencia simulada mínima: 0,796.
- Sorteo: 3 510 puntos. `sha256` de la muestra:
  `76e34bbfc6cd307c9c3a0a0efe70ffb6f1cc17792af6f85b7832a7598a7a3fb4`.
- Verificado: repetir el sorteo da un archivo idéntico; sin puntos repetidos ni
  fuera de su dominio o estrato. En la muestra, el menor número de puntos
  interiores en una clase de un mapa principal y una AOI es **173** (mínimo 50).
- El primer sorteo se hizo antes de versionar el código (metadatos: commit
  `23deaa7` con cambios sin commit). La `sha256` permite comprobar que el código
  versionado reproduce la misma muestra.
- **Regeneración documentada:** tras el primer sorteo se corrigieron avisos de
  tipos del script y de una función (sin cambiar el cálculo). Como Snakemake
  detecta el cambio de código y la salida está protegida, se guardó una copia, se
  eliminó la muestra y se volvió a generar con el flujo el mismo día. La `sha256`
  fue **idéntica**. Antes del commit se corrigieron otros avisos de tipos
  (`pyright` aún no había revisado los archivos nuevos). Tras el commit, la
  muestra se vuelve a generar con el flujo para que sus metadatos apunten al
  commit del código; debe conservar la `sha256` indicada arriba. El commit y el
  estado del árbol vigentes son los de
  `muestra_validacion_metadatos.json`.
- No se etiquetó la muestra ni se calculó ninguna exactitud.

## Consecuencias

**Positivas**
- El tamaño sale de criterios declarados y se puede recalcular.
- Una sola muestra sirve a las tres estrategias.

**Negativas**
- El reparto no es proporcional entre AOI: hay que usar estimadores ponderados.
  Por eso McNemar no decide (ADR-0016).
- La comparación principal deja fuera lo urbano y los bordes.
- Se calcularon proporciones de clase y discrepancias entre mapas antes de
  aprobar la familia de comparaciones y el método ad hoc. Esas cifras podrían
  influir en esas decisiones; se declara, y no deben elegirse según convenga al
  resultado.

**Pendientes**
- Validación del profesor guía, incluidos el ancho del buffer y la exclusión de
  lo urbano.
- Definir qué se reporta sobre lo urbano fuera de la comparación principal.
- ~~Revisar McNemar (ADR-0016).~~ Resuelto el 2026-11-30 en el ADR-0016.
- Revisar la unidad mínima de mapeo: los metadatos de `observedEventA` declaran
  «100.0 m» en AOI01 y AOI03 y «225.0 m» en AOI04; la configuración usa 225 m²
  para todas. No se cambió.
- ~~Implementar el muestreo en el flujo con pruebas.~~ Ver sección 7. La
  evidencia exploratoria previa está en
  `docs/verificaciones/exploratorio/` (no versionado): `diseno_muestra.py`,
  `discrepancia_muestra.py`, `algoritmo_muestra.py`, `simula_potencia.py`,
  `limite_precision.py`, `geometria_muestra.py` y `geometria_ancho2.py`.

## Referencias

- Ren, H., Cai, G., Zhao, G., & Li, Z. (2018). Accuracy assessment of the
  GlobeLand30 dataset in Jiangxi Province. *International Archives of the
  Photogrammetry, Remote Sensing and Spatial Information Sciences, XLII-3.*
  https://isprs-archives.copernicus.org/articles/XLII-3/1481/2018/isprs-archives-XLII-3-1481-2018.pdf
- Food and Drug Administration (2016). *Non-Inferiority Clinical Trials to
  Establish Effectiveness. Guidance for Industry.*
  https://www.fda.gov/downloads/Drugs/Guidances/UCM202140.pdf (se leyeron los
  pasajes sobre margen, intervalo y tamaño).
- Heil, A., & Pettinari, M. L. (2021). *ESA CCI ECV Fire Disturbance: D1.1 User
  Requirements Document*, versión 7.2. (se leyó el pasaje sobre validación; el
  requisito de GCOS-200 se cita **de segunda mano**).
- Walker, E., & Nowacki, A. S. (2011). Understanding equivalence and
  noninferiority testing. *Journal of General Internal Medicine.*
  https://doi.org/10.1007/s11606-010-1513-8 (leído en una copia de un curso
  universitario; volumen y páginas `[POR VERIFICAR]`).
- Foody, G. M. (2009). *Remote Sensing of Environment*, 113(8), 1658–1663.
  https://doi.org/10.1016/j.rse.2009.03.014
- Olofsson, P. et al. (2014). *Remote Sensing of Environment*, 148, 42–57.
  https://doi.org/10.1016/j.rse.2014.02.015
- Stehman, S. V. (2014). *International Journal of Remote Sensing*, 35(13),
  4923–4939. https://doi.org/10.1080/01431161.2014.930207
