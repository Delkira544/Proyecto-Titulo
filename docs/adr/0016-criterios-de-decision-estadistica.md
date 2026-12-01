# ADR-0016: Decidir superioridad y equivalencia con la diferencia ponderada y reportar McNemar como información

| Campo | Valor |
|---|---|
| **Estado** | Aceptado. Δ = 0,05 y regla de McNemar (enmienda) definidos con el usuario el 2026-11-30; validación del profesor guía **pendiente** |
| **Fecha** | 2026-09-29 |
| **Origen** | Revisión posterior a la Fase 1 |
| **Relacionado con** | RF-15, RNF-05, OE4, HU-04.3, ADR-0013, ADR-0015, ADR-0028 |

## Contexto

El objetivo general plantea dos preguntas distintas:

1. Si el umbral regional **supera** al internacional.
2. Si el umbral regional **se acerca** al desempeño del ad hoc.

La primera es una pregunta de diferencia. La segunda es una pregunta de
equivalencia, que no se responde con una prueba de diferencia convencional:
no encontrar una diferencia significativa no demuestra que dos métodos sean
equivalentes. Foody (2009) plantea el uso de intervalos de confianza para
evaluar diferencia, equivalencia y no inferioridad entre exactitudes.

Además, el número de comparaciones (índices × estratos × áreas de interés ×
pares de estrategias) exige controlar el error por comparaciones múltiples.

## Opciones consideradas

1. **Comparar las exactitudes sin prueba estadística.**
   *Limitación:* no distingue diferencias reales del error de muestreo.
2. **Solo pruebas de diferencia.**
   *Limitación:* no permite concluir equivalencia.
3. **Prueba de McNemar para las diferencias y un criterio de equivalencia
   basado en intervalos de confianza, con corrección por comparaciones
   múltiples.** Era la opción adoptada hasta la enmienda del 2026-11-30.
4. **Diferencia de exactitud ponderada según el diseño para decidir
   superioridad y equivalencia; McNemar solo como información.** *Ventaja:*
   decisión coherente con la muestra estratificada. *Limitación:* usarla sobre
   la diferencia pareada es aplicación propia y se apoya en una aproximación
   normal.

## Decisión

Se adopta la opción 4 (enmienda del 2026-11-30, **antes** de etiquetar la muestra
y de calcular cualquier exactitud). Reemplaza la regla anterior, que exigía además
McNemar significativo para declarar superioridad.

- **Margen de equivalencia Δ = 0,05** (5 puntos porcentuales de exactitud
  global). Es **criterio propio** del proyecto; su justificación está abajo.

### 1. Estimador que decide

Para cada comparación e índice, d = exactitud global de A − exactitud global de
B, con **A = regional**.

- En cada punto, y = acierto_A − acierto_B (−1, 0 o 1).
- d y su error estándar (EE) se estiman con los pesos del diseño: media
  estratificada y su varianza, **con** corrección de población finita (Stehman,
  2014, ec. 3 y 25–26).
- **Principal:** estratos interiores AOI × uso (borde de 1 píxel excluido,
  ADR-0028).

**Respaldo.** Stehman (2014, ec. 1–3 y 25–26, pp. 4926–4931) formula el
estimador y su varianza para la **media poblacional de una observación y_u**,
y señala que y_u se define según el parámetro que se quiera estimar. La
diferencia de exactitud es la media de y_u = acierto_A − acierto_B (por
linealidad, la media de las diferencias es la diferencia de las medias). El
artículo ejemplifica con valores 0 y 1: **usar −1, 0 y 1 para comparar dos mapas
es aplicación propia de ese estimador general**; no se halló una fuente que
desarrolle exactamente el caso pareado estratificado. Se valida además: (a) con
un solo estrato y sin corrección finita coincide con Foody (2009, ec. 11) salvo
n/(n − 1); (b) una prueba automática sobre una población sintética comprueba que
el estimador es insesgado y que la varianza estimada concuerda con la
observada.

### 2. Familia y corrección por comparaciones múltiples

Familia de **4** hipótesis (ADR-0028):

| Índice | Comparación | Pregunta | Valor p unilateral |
|---|---|---|---|
| dNBR | regional − internacional | Superioridad | 1 − Φ(d / EE) |
| RdNBR | regional − internacional | Superioridad | 1 − Φ(d / EE) |
| dNBR | regional − ad hoc | Equivalencia | máx{1 − Φ((d + Δ)/EE); 1 − Φ((Δ − d)/EE)} |
| RdNBR | regional − ad hoc | Equivalencia | máx{1 − Φ((d + Δ)/EE); 1 − Φ((Δ − d)/EE)} |

En equivalencia, el valor p es el mayor de las dos pruebas unilaterales (Walker y
Nowacki, 2011).

**Holm** sobre los 4 valores p, con α = **0,025 unilateral** para la familia:
se ordenan de menor a mayor y se informa el valor p ajustado
p̃₍ₖ₎ = máx_{j ≤ k} mín{1; (4 − j + 1)·p₍ⱼ₎}. Una hipótesis pasa el umbral
**nominal** si p̃ ≤ 0,025; el paso más exigente es 0,025/4, el usado para
dimensionar la muestra (ADR-0028).

**Respaldo de Holm:** la guía de la FDA (2022, *Multiple Endpoints in Clinical
Trials*, «The Holm Procedure», p. 18) describe el procedimiento escalonado: se
ordenan los valores p, se comparan con α/m, α/(m−1), …, α y se detiene en el
primero que no pasa; señala además (p. 19) que no requiere supuestos sobre la
correlación entre pruebas. Es una guía de ensayos clínicos, usada aquí por el
método. El artículo original (Holm, 1979) **no se pudo leer** (acceso
rechazado) y sigue `[POR VERIFICAR]`.

El nivel 0,025 unilateral corresponde, sin corrección, al intervalo del 95 %: en
superioridad equivale a una prueba bilateral al 0,05; en equivalencia es más
estricto que el 90 % habitual de dos pruebas unilaterales al 0,05.

### 3. Qué se concluye

- **Superioridad** (por índice): «la regional supera a la internacional» solo si
  p̃ ≤ 0,025. Si no, «**no se demostró** superioridad»; no significa que sean
  iguales.
- Si el intervalo del 95 % de d queda entero **bajo** cero, se informa como
  hallazgo **descriptivo** que favorece a la internacional. No es una decisión de
  la familia.
- **Equivalencia** (por índice): «la regional es equivalente a la ad hoc en
  exactitud global, con Δ = 0,05» solo si p̃ ≤ 0,025. Si no, «**no se demostró**
  equivalencia»; no significa que difieran.
- No se combina un índice con otro ni se elige después el más favorable.
- Si ψ (proporción en que discrepan los dos mapas) es menor que Δ, se declara
  junto a la decisión de equivalencia.
- Si EE = 0 (ningún par discordante en la muestra), la comparación se informa
  como **no evaluable** con esta aproximación.

**Intervalos que se reportan** para cada comparación: el del 95 % sin ajuste
(d ± 1,96·EE) y el simultáneo conservador de Bonferroni (d ± 2,498·EE, que
corresponde a 0,025/4 por lado). **Decide p̃.** Como Holm es menos conservador que
Bonferroni, una hipótesis puede demostrarse aunque el intervalo de Bonferroni
cruce el límite; en ese caso se dice expresamente.

### 3 bis. Qué es «en el límite» (fijado antes de etiquetar la muestra)

La aproximación normal puede declarar de más. En la literatura leída, Romano et
al. (2013, actas de JSM, estudio de simulación con muestras simples) observan
que el intervalo normal para proporciones pareadas **cubre menos** de lo nominal
en muchas condiciones; recomiendan una versión ajustada, definida para una sola
tabla y no para muestras estratificadas, por lo que no se adopta.

En su lugar, **criterio propio con control del error:** antes de leer la
referencia se simula, **solo con los mapas**, el borde de cada hipótesis nula
para todos los repartos extremos de la diferencia entre estratos
(|r_h| ≤ ψ_h) y se calcula el umbral nominal que mantiene la tasa de falsos
positivos en el nivel de cada paso de Holm, **en el peor de esos repartos**
(regla `calibrate_decision_thresholds`, `src/burnsev/decision.py`; salida
`results/tables/umbrales_decision.csv`).

Cada hipótesis recibe una de tres decisiones:

| Decisión | Condición (Holm, paso k) | Qué se escribe |
|---|---|---|
| **Demostrada** | pasa en el nivel nominal y p ≤ umbral calibrado, igual que las anteriores | Se afirma la superioridad o la equivalencia |
| **En el límite** | pasa el nivel nominal pero no el calibrado (o una anterior quedó en el límite) | «Resultado en el límite: depende de la aproximación»; **no se afirma** |
| **No demostrada** | no pasa el nivel nominal, o un paso anterior no pasó | «No se demostró» |

Así, la «distancia» no es un número elegido a mano: es el tramo entre el umbral
nominal y el calibrado de cada hipótesis y paso.

| Hipótesis | Paso 1 (0,00625) | Paso 2 (0,00833) | Paso 3 (0,0125) | Paso 4 (0,025) | Error real del nominal en el peor caso, pasos 1 / 4 |
|---|---|---|---|---|---|
| dNBR, superioridad | 0,00397 | 0,00559 | 0,00891 | 0,01972 | 0,0091 / 0,0309 |
| dNBR, equivalencia | 0,00380 | 0,00534 | 0,00865 | 0,01922 | 0,0095 / 0,0315 |
| RdNBR, superioridad | 0,00444 | 0,00610 | 0,00963 | 0,02088 | 0,0085 / 0,0294 |
| RdNBR, equivalencia | 0,00382 | 0,00539 | 0,00864 | 0,01937 | 0,0095 / 0,0312 |

Límites: el peor caso es extremo (casi toda la diferencia concentrada en pocos
estratos), por lo que la calibración es **conservadora**; usa la aproximación
multinomial por estrato y tiene error de Monte Carlo (2 000 000 de réplicas en
los peores repartos). Con el umbral calibrado, la potencia para una equivalencia
**firme** en RdNBR con diferencia real de 2 puntos baja de 0,799 a **0,749**
(en dNBR, de 0,981 a 0,972). El tamaño de la muestra no se cambia: ya está
sorteada.

### 4. Regla de McNemar

McNemar **se calcula y reporta, pero no interviene en ninguna decisión.**

- **Pares** (HU-04.3), en dNBR y en RdNBR: regional–internacional,
  regional–ad hoc e internacional–ad hoc. BAI y MIRBI no tienen estrategia
  internacional.
- **Datos:** los puntos interiores, **sin ponderar**: b = puntos que acierta solo
  A; c = puntos que acierta solo B.
- **Estadístico** (Foody, 2004, ec. 5): z = (b − c) / √(b + c), sin corrección de
  continuidad; valor p bilateral. Se informan b, c, z y p **sin ajuste** por
  comparaciones múltiples. Si b + c = 0, no se calcula.
- **Advertencia obligatoria en cada tabla:** «McNemar no considera los pesos del
  diseño estratificado; se reporta como información y no sustenta las
  decisiones».
- Si McNemar y la decisión ponderada no coinciden, se reportan ambos y **la
  decisión no cambia**.

**Internacional frente a ad hoc** no responde ninguna de las dos preguntas: se
reporta de forma **descriptiva** (d ponderada, intervalo del 95 % sin ajuste y
McNemar), sin decisión y fuera de la familia.

**Por qué McNemar no decide.** Foody (2004, p. 629; 2009, p. 1659) lo presenta o
discute suponiendo **muestreo aleatorio simple**. Aquí la fracción muestreada
cambia entre estratos interiores en un factor de unas 4,7 (de 0,068 % a 0,32 %).
Por ejemplo, AOI04 es el 50,9 % del área interior y recibe el 18,2 % de los
puntos interiores. El conteo sin ponderar describe la composición de la muestra,
no la zona. Estas fuentes no evalúan el caso estratificado: **descartarlo como
criterio es razonamiento propio**, apoyado además en que Stehman (2014) muestra
que los estimadores por conteos quedan sesgados cuando los estratos no son las
clases del mapa.

### 5. Análisis secundarios (sin decisión)

Sin borde excluido (todos los estratos, interiores y de borde), borde de 2
píxeles (dominio, con el estimador de razón de Stehman, 2014, ec. 27–29),
resultados por AOI o uso de suelo, y cualquier otro índice o método: d con su
intervalo del 95 % sin ajuste, marcados como **descriptivos**.

### 6. Control del error

La primera simulación exploratoria repartía la diferencia en proporción a la
discrepancia y daba, en equivalencia de dNBR, 0,0073 frente a 0,00625. **La
calibración de la sección 3 bis la reemplaza:** en el peor reparto el error del
umbral nominal es mayor, y **afecta también a la superioridad**.

Este registro, con su enmienda, debe quedar con commit **antes de ejecutar la
evaluación de exactitud**. Ni Δ ni estas reglas se cambian después de conocer
resultados.

## Alcance de las tablas de exactitud (fijado antes de etiquetar, 2026-11-30)

Para cada mapa se calculan matriz de confusión (proporciones de área estimadas y
conteos muestrales), exactitud global, de usuario y de productor de ambas clases
con intervalo del 95 % (aproximación normal, recortado a [0, 1]) y Kappa como
métrica secundaria sin intervalo (ADR-0015), con los estimadores de razón
estratificada de Stehman (2014, ec. 27–29).

| Grupo | Mapas | Uso |
|---|---|---|
| **principal** | dNBR y RdNBR: internacional; regional y ad hoc con Otsu | Base de los resultados |
| **sensibilidad_kde** | dNBR y RdNBR: regional y ad hoc con KDE | Descriptivo |
| **descriptivo_bai_mirbi** | BAI y MIRBI: regional y ad hoc, Otsu y KDE | Descriptivo; sin estrategia internacional (ADR-0026 sigue propuesto) |

- Resultados con las tres AOI juntas y por AOI.
- Ancho de borde **1 píxel** (principal), 0 y 2 (sensibilidad; el de 2, como
  dominio de la muestra).
- Donde un mapa no tiene clase (sin umbral), las cifras describen **solo la
  parte con clase** y se informa la **cobertura** del mapa; esos mapas no son
  comparables directamente con los de cobertura completa.
- Una exactitud de usuario o productor con menos de 50 puntos en el denominador
  se marca de **baja precisión**; con error estándar 0, el intervalo normal **no
  es informativo** y se marca.
- La muestra se dimensionó para dNBR y RdNBR: el mínimo de 50 no está
  garantizado en los demás mapas.
- Lo urbano y las demás zonas fuera del marco común **no están cubiertos**
  (ADR-0028).
- Esta etapa **no** calcula diferencias ni decisiones (HU-04.3).

**Adición posterior a los resultados (2026-11-30):** matrices y exactitudes **por
uso de suelo** (forestal y «otras»), con las tres AOI juntas y cruzadas por AOI,
porque el OE4 pide ese desglose y no se había incluido arriba. Es **descriptiva**,
se definió **conociendo** las exactitudes por AOI y las diferencias pareadas por
uso, y no cambia estimadores, umbrales, mapas, muestra ni decisiones. Se aplican
las mismas marcas de baja precisión y error estándar 0.

## Registro de ejecución

- **Regla y umbrales calibrados:** commit `ea83efa` (2026-11-30 16:02).
- **Código de etiquetado y exactitud, y alcance de las tablas:** commit
  `5cd8efd` (16:05), probado antes con datos sintéticos.
- **Evaluación de exactitud (HU-04.2):** 2026-11-30 16:05:58, desde `5cd8efd` sin
  cambios pendientes (`results/processed/validacion/exactitud/exactitud_metadatos.json`).
  Verificada con un recálculo independiente de 148 cifras (diferencia máxima
  6 × 10⁻¹⁶). Los commits son locales: no hay respaldo externo de las fechas.
- **Código de comparación (HU-04.3):** commit `f4e2cf7` (16:13), escrito
  **después** de conocer las exactitudes pero aplicando sin cambios las reglas de
  `ea83efa`; probado antes con datos sintéticos.
- **Comparación (HU-04.3):** 2026-11-30 16:13:37, desde `f4e2cf7` sin cambios
  pendientes (`comparacion_metadatos.json`). Un cálculo escrito aparte reprodujo
  las 4 decisiones, las diferencias, los errores, los valores p y los conteos de
  McNemar.
- **Desglose por uso de suelo (adición posterior):** 2026-11-30 23:27:04, desde
  `34964bf` sin cambios pendientes. Las filas de totales y las tres tablas de
  comparación quedaron iguales; un recálculo aparte de las 1 668 celdas por uso
  coincidió (diferencia máxima 1 × 10⁻¹⁶).
- Los resultados **ya se conocen**: cualquier cambio de reglas, umbrales o
  parámetros es posterior a ellos y debe declararse como tal.

## Resultado de las decisiones (2026-11-30)

d = exactitud global de la regional menos la de la otra estrategia, en puntos;
interior (borde de 1 píxel excluido), tres AOI, 3 192 puntos.

| Índice | Comparación | d | IC 95 % | p ajustado (Holm) | Decisión |
|---|---|---|---|---|---|
| dNBR | superioridad frente a internacional | +4,96 | [3,61; 6,31] | 9,6 × 10⁻¹³ | **Demostrada** |
| RdNBR | superioridad frente a internacional | +12,61 | [11,03; 14,19] | 5,0 × 10⁻⁵⁵ | **Demostrada** |
| dNBR | equivalencia con ad hoc (Δ = 5) | +11,62 | [10,38; 12,85] | 1 | **No demostrada** |
| RdNBR | equivalencia con ad hoc (Δ = 5) | +32,32 | [30,99; 33,64] | 1 | **No demostrada** |

Las dos superioridades pasan también el umbral calibrado; ninguna decisión
quedó «en el límite». Sus intervalos de Bonferroni no cruzan cero. La
discrepancia entre mapas (ψ) supera Δ en las cuatro comparaciones.

**Observación descriptiva, no prevista como decisión:** en regional frente a ad
hoc, el intervalo del 95 % queda entero **sobre** +5 en ambos índices. Es decir,
los datos no son compatibles con una diferencia dentro del margen y van a favor
de la regional. La regla registrada solo permite decidir «no se demostró
equivalencia»; esta lectura se declara como posterior y descriptiva.

**La ventaja de dNBR sobre la internacional (4,96 puntos)** es casi del tamaño
de Δ. Δ se definió para equivalencia y no es un umbral de importancia de la
superioridad.

**McNemar (informativo):** en los tres pares y ambos índices, los conteos van en
el mismo sentido que las diferencias ponderadas (regional > internacional > ad
hoc), con p bilateral menor que 10⁻¹³ sin ajuste. No considera los pesos del
diseño y no sustenta ninguna decisión. **Internacional frente a ad hoc**
(descriptivo): +6,7 [5,7; 7,6] en dNBR y +19,7 [18,4; 21,1] en RdNBR a favor de
la internacional.

**Sensibilidades (descriptivas, intervalo del 95 % sin ajuste):**

- **Ancho de borde 0 y 2:** las cuatro diferencias conservan el signo (dNBR
  frente a internacional: +4,4 y +4,6; frente a ad hoc: +10,3 y +12,1; RdNBR:
  +11,3 y +12,5; +28,7 y +34,2).
- **KDE (ADR-0027):** frente a la internacional se mantienen +5,0 (dNBR) y +12,6
  (RdNBR). **Frente a la ad hoc con KDE, dNBR cambia de lectura: −0,8
  [−1,8; +0,2]**, aunque solo en el **59 %** del área donde ambos mapas tienen
  clase, por lo que no es comparable con el principal. En RdNBR, +21,3 en el
  81 % del área. La ventaja frente a la ad hoc **depende del método ad hoc**, al
  menos en dNBR.
- **Por AOI:** la diferencia no es homogénea. Frente a la internacional, dNBR en
  AOI03 incluye cero ([−0,1; 4,2]). Frente a la ad hoc, RdNBR pasa de +7,6 en
  AOI04 a **+74,8 en AOI01**; en dNBR, AOI04 da +4,8 [2,8; 6,9].
- **Por uso:** las ventajas de la regional son mayores en «otras» que en
  forestal; frente a la ad hoc en dNBR, +2,5 en forestal y +32,5 en «otras».

**Alcance.** «La regional supera a la internacional» se refiere a exactitud
global quemado / no quemado, **concordancia con EMSR859** (ADR-0007), en este
evento, sin lo urbano ni los bordes, para dNBR y RdNBR con Otsu. No dice nada de
las clases de severidad (ADR-0020). La ad hoc evaluada es la del ADR-0024:
Otsu sobre toda la zona de trabajo del evento, que incluye mucho terreno no
quemado, a diferencia de la calibración regional; el resultado **no se
generaliza a toda estrategia ad hoc**. No se investigó la causa de su
desempeño.

## Exactitud por uso de suelo (descriptiva, posterior a los resultados)

Exactitud global en %, con intervalo del 95 %; interior (1 píxel excluido), tres
AOI. Forestal: 2 003 puntos (423 quemados en la referencia). «Otras»: 1 189
puntos (76 quemados). **Sin lo urbano.**

| Uso | Índice | Internacional | Regional (Otsu) | Ad hoc (Otsu) |
|---|---|---|---|---|
| Forestal | dNBR | 88,1 [86,1; 90,2] | 92,1 [90,4; 93,7] | 89,6 [87,7; 91,5] |
| Forestal | RdNBR | 84,0 [81,8; 86,2] | 93,1 [91,5; 94,6] | 69,5 [67,5; 71,4] |
| Otras | dNBR | 87,5 [84,8; 90,3] | 94,8 [93,0; 96,7] | 62,3 [59,3; 65,4] |
| Otras | RdNBR | 75,1 [71,8; 78,4] | 95,8 [94,1; 97,5] | 43,6 [40,4; 46,7] |

- En «otras», la exactitud de **usuario** de quemado es baja en todas las
  estrategias (regional 61,2 en dNBR y 65,8 en RdNBR; internacional 38,7 y 24,0;
  ad hoc 17,2 y 12,3): mucho de lo que se mapea como quemado no lo está según
  EMSR859. La exactitud global alta se apoya en que casi todo es no quemado.
- En dNBR, la regional tiene **menor exactitud de productor** de quemado que las
  otras dos (forestal: 92,0 frente a 98,8 y 97,5): omite más área quemada.
- Cruce por AOI: en forestal de AOI03 con dNBR, la regional (91,9) queda apenas
  bajo la internacional (92,4) y la ad hoc (92,8) en la estimación puntual; no
  se calculó una diferencia pareada para ese cruce.
- En «otras» por AOI hay **menos de 50 puntos quemados** en las tres (23, 39 y
  14): sus exactitudes de productor, y varias de usuario, son de baja precisión.
  Los valores de 100 con error estándar 0 no tienen un intervalo informativo.
- Las tablas completas, con KDE, BAI, MIRBI y anchos 0 y 2, están en
  `results/tables/exactitud_*.csv` (columna `uso`).

## Justificación de Δ = 0,05 (actualización 2026-11-30)

### Qué significa

La estrategia regional se declara equivalente a la ad hoc solo si las dos
pruebas unilaterales lo demuestran tras la corrección de Holm (sección 3), es
decir, si el intervalo de la diferencia al nivel de su paso queda **entero**
dentro de (−0,05; +0,05). No basta con que la diferencia observada sea menor que 0,05, ni
con que una prueba de diferencia no sea significativa. Δ no define la
superioridad, que se evalúa contra cero.

### Naturaleza del valor

Foody (2009, pp. 1659–1660) pide que quien analiza especifique, al inicio, la
diferencia mínima con importancia o la zona de indiferencia, según la tarea. En
lo leído no recomienda un valor. En la búsqueda acotada realizada tampoco se
halló un Δ estándar para exactitud de mapas de área quemada; eso no prueba que no
exista. **Las fuentes respaldan fijar un margen y hacerlo antes; no respaldan el
número 0,05.** El número es un juicio del autor.

### Por qué 0,05

1. **Tolerancia práctica (el argumento principal).** Para el uso previsto
   (comparar dos formas de obtener el corte entre quemado y no quemado), se juzga
   que una diferencia neta inferior a 5 aciertos por cada 100 píxeles no
   justifica preferir la estrategia ad hoc, que requiere calcular umbrales con
   imágenes de cada evento, sobre una regional ya calibrada. En la zona de
   trabajo (80 786 ha), 5 puntos son una diferencia neta de unas 4 039 ha de
   aciertos. Es un juicio de valor, discutible y no medido con usuarios.
2. **No más estricto, por la referencia.** EMSR859 es una estimación (ADR-0007).
   El ADR-0020 registra que su área quemada difiere entre productos: en AOI04,
   12 781 frente a 13 672 ha (891 ha, cerca de 1,1 puntos de la zona de las tres
   AOI), y en AOI03 completa, 7 894 frente a 8 503 ha. Parte puede deberse a la
   fecha y el sensor, así que **no es una medida del error** de la referencia.
   Aun así, aconseja no dar importancia práctica a diferencias de ese orden (1 a
   2 puntos).
3. **No más amplio, por exigencia.** Con 0,10 se aceptarían como equivalentes
   mapas con una diferencia neta de hasta unos 8 079 ha de aciertos, tolerancia
   que se juzga excesiva.
4. **Tamaño de muestra (argumento secundario).** Con los supuestos del análisis
   (potencia 80 %, discrepancia ψ = 0,20, diferencia real 0, muestreo aleatorio
   simple, nivel de Holm más exigente con 4 pruebas, **aún no aprobadas**), Δ de
   0,02; 0,03; 0,05 y 0,10 requiere unos 7 142; 3 174; 1 143 y 286 puntos. La
   fórmula del tamaño es una deducción propia `[POR VERIFICAR]`, basada en la
   varianza de Foody (2009, ec. 11). Como EMSR859 etiqueta los puntos sin
   fotointerpretación, **este argumento es débil** y no es la razón de la
   elección; además, agregar puntos más cercanos entre sí puede aportar menos
   información independiente (ADR-0013, fuente pendiente).

### Límites que deben declararse

- **5 puntos no es poco respecto de lo quemado.** La exactitud global incluye
  mucho terreno no quemado. Ejemplo **hipotético**: si lo quemado fuera el 20 %
  de la zona, 5 puntos equivaldrían a una cuarta parte de esa superficie. Por
  eso «equivalente» significa **equivalente en exactitud global con este
  margen**, no en la detección de lo quemado. Se reportan siempre las
  exactitudes de usuario y de productor del área quemada (ADR-0015).
- Se reporta el intervalo completo, en puntos, para que pueda juzgarse con otro
  margen. Eso no cambia la decisión registrada.
- **No es una decisión completamente a ciegas.** Antes de fijar Δ se vieron las
  primeras cuatro filas de `severidad_conteo_clases.csv` (totales por clase de
  mapas de AOI01, sin referencia), que permiten intuir una cota de discrepancia
  para dNBR en esa AOI. También se conocían las áreas del ADR-0020. No se había
  calculado la discrepancia entre mapas ni ejecutado la evaluación de exactitud.
  El valor no se calculó a partir de esas cifras.
- Por la desigualdad |diferencia de exactitud| ≤ ψ (caso binario, misma
  referencia), si dos mapas discrepan en menos de 5 % de la zona, la equivalencia
  poblacional se cumple por construcción. Si ocurre, se declara junto con ψ.

### Mantención del 95 %

Se conserva el nivel de 0,025 por lado (intervalo del 95 % antes de corregir).
Walker y Nowacki (2011) indican que dos pruebas unilaterales a nivel α
corresponden a un intervalo de (1 − 2α): 90 % para α = 0,05. Exigir 0,025 es
**más conservador** para declarar equivalencia.

## Consecuencias

**Positivas**
- Las dos preguntas del objetivo general quedan respondidas con criterios
  explícitos y definidos antes de conocer los resultados.

**Negativas**
- La corrección por comparaciones múltiples reduce la potencia estadística
  en cada comparación individual.
- La regla decisoria usa los estimadores de Stehman de una forma que ese trabajo
  no presenta.
- La enmienda se decidió conociendo la discrepancia entre mapas y la geometría de
  referencia usada para el diseño, aunque sin ninguna exactitud calculada.

**Pendientes (antes de evaluar)**
- Validación de Δ por el profesor guía.
- ~~Fijar y justificar Δ.~~ Fijado el 2026-11-30.
- ~~Definir la familia de comparaciones para la corrección de Holm y el método ad
  hoc de la comparación principal.~~ *Actualización 2026-11-30
  ([ADR-0028](0028-diseno-muestra-bordes-semilla.md)):* 4 comparaciones, en dNBR
  y RdNBR, regional frente a internacional y frente a ad hoc, con las tres AOI
  juntas; regional y ad hoc con Otsu.
- ~~Definir el tratamiento de los píxeles sin umbral.~~ *ADR-0028:* la
  comparación principal usa el marco común con clase en los seis mapas; lo
  urbano queda fuera.
- ~~Revisar la prueba de McNemar.~~ Resuelto el 2026-11-30 (secciones 1 a 4).
- Validación de la enmienda por el profesor guía.
- ~~Fijar qué es «en el límite».~~ Fijado en la sección 3 bis.
- Leer Holm (1979) (el procedimiento está respaldado por la guía de la FDA).
- Verificar la fórmula del tamaño de muestra y, si aparece, una fuente que
  desarrolle el caso pareado estratificado.
- ~~Evaluar las exactitudes en el flujo, con pruebas sobre datos sintéticos.~~
  Hecho (etapas 13 y 14).

## Referencias

- U.S. Food and Drug Administration (2022). *Multiple Endpoints in Clinical
  Trials. Guidance for Industry.* https://www.fda.gov/media/162416/download
- Romano, J. L., Kim, E. S., Rodríguez de Gil, P., Pham, T., Wu, P.-C., Nguyen,
  D., & Kromrey, J. (2013). Interval estimation for the difference between
  correlated proportions. *JSM Proceedings, Social Statistics Section.*
  https://ww2.amstat.org/meetings/proceedings/2013/data/assets/handouts/308925_81499.pdf
  (actas de congreso; no consta revisión por pares)
- Walker, E., & Nowacki, A. S. (2011). Understanding equivalence and
  noninferiority testing. *Journal of General Internal Medicine.*
  https://doi.org/10.1007/s11606-010-1513-8 `[POR VERIFICAR volumen y páginas]`
- Stehman, S. V. (2014). *International Journal of Remote Sensing*, 35(13),
  4923–4939. https://doi.org/10.1080/01431161.2014.930207 (estimadores del
  ADR-0013; no fija Δ).
- Foody, G. M. (2004). *Photogrammetric Engineering & Remote Sensing*, 70(5),
  627–633. https://doi.org/10.14358/PERS.70.5.627
- Foody, G. M. (2009). Classification accuracy comparison: Hypothesis tests
  and the use of confidence intervals in evaluations of difference,
  equivalence and non-inferiority. *Remote Sensing of Environment*, 113(8),
  1658–1663. https://doi.org/10.1016/j.rse.2009.03.014
- Holm, S. (1979). A simple sequentially rejective multiple test procedure.
  *Scandinavian Journal of Statistics*, 6(2), 65–70. `[POR VERIFICAR: no leído]`
