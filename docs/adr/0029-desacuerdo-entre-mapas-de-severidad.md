# ADR-0029: Comparar la severidad entre estrategias por diferencia de umbrales y desacuerdo entre mapas

| Campo | Valor |
|---|---|
| **Estado** | Aceptado (usuario, 2026-12-01); pendiente del profesor guía |
| **Fecha** | 2026-12-01 |
| **Origen** | Segundo nivel de validación del ADR-0020 (OE5 propuesto) |
| **Relacionado con** | ADR-0020, ADR-0022, ADR-0023, ADR-0024, ADR-0026, ADR-0027, ADR-0028 |

## Contexto

El ADR-0020 decidió validar contra EMSR859 solo quemado / no quemado y comparar
los **niveles de severidad** entre estrategias sin referencia externa, con tres
elementos: diferencia entre umbrales, desacuerdo entre mapas y estabilidad de los
umbrales regionales. La estabilidad ya existe (etapa 09: IQR, CV y
leave-one-out). Faltaban los otros dos. Este registro fija **antes de calcular**
qué se mide y cómo se lee. Los resultados de exactitud binaria ya se conocen; los
de esta comparación, no.

## Decisión

**Alcance.** Es una **descripción**: no hay decisión estadística, margen ni
corrección por comparaciones múltiples. Las cifras son un **censo** de los
píxeles de la zona de trabajo, así que no se calculan errores de muestreo.

**Mapas y pares.** Los mapas de la etapa 10 (clases 1 sin quemar, 2 baja,
3 moderada, 4 alta; 0 sin dato). Pares: regional–internacional, regional–ad hoc e
internacional–ad hoc. Grupos, como en la exactitud (ADR-0027): *principal*
(dNBR y RdNBR con Otsu), *sensibilidad KDE* y *descriptivo BAI y MIRBI* (solo
regional frente a ad hoc, porque no hay corte internacional; el ADR-0026 sigue
propuesto).

**Dominio.** Píxeles de la zona de trabajo de estratos forestal y otras. **Lo
urbano se excluye** de todos los mapas (no hay mapa regional urbano). El par se
evalúa en los píxeles donde **ambos** mapas tienen clase; se informa la cobertura
(fracción del dominio con clase en ambos). **No se usa la referencia EMSR859 ni se
excluyen bordes**, porque no hay nada que mitigar sin referencia. Se informa por
AOI, por estrato y en conjunto.

**Diferencia entre umbrales.** Para cada índice, estrato, método y corte: el
corte internacional (publicado), la mediana regional (con su IQR, CV y estado de
estabilidad de la etapa 09 y la desviación máxima del leave-one-out) y el corte ad
hoc de cada AOI. Se reportan las diferencias regional−internacional,
ad hoc−internacional y ad hoc−regional, esta última también relativa al IQR
regional, y si el corte internacional y el ad hoc caen dentro del IQR regional.
**El IQR es la variación entre incendios de la calibración, no un intervalo de
confianza**: la marca solo ubica un corte frente a esa variación.

**Desacuerdo entre mapas.** Con la matriz de cruce de proporciones entre dos
mapas (filas: primera estrategia del par; columnas: segunda):

- **Desacuerdo total** D = 1 − Σ p_ii.
- **Desacuerdo de cantidad** Q = ½ Σ |p_i+ − p_+i|: diferencia entre las
  superficies que cada mapa asigna a cada clase.
- **Desacuerdo de asignación** A = D − Q: píxeles que, aun con la misma cantidad
  por clase, están en otro lugar. Se verifica con la fórmula directa
  A = Σ mín(p_i+ − p_ii, p_+i − p_ii).
- **Medidas ordinales propias** (las clases tienen orden): proporción de los
  píxeles discordantes que difieren en **una sola clase**, y diferencia media de
  clase (segunda menos primera estrategia; positiva si la segunda asigna mayor
  severidad).

Se calculan en dos dominios: **todos** los píxeles con clase en ambos mapas, y
solo los **quemados en alguno** (clase mayor que 1 en al menos un mapa), porque
en el primero domina el acuerdo en lo no quemado. Se guardan las matrices de cruce
con conteos y la superficie por clase de cada mapa, en hectáreas.

**Fuente.** La descomposición en cantidad y asignación es de Pontius y Millones
(2011), ecuaciones 2 a 7 (`PontiusMillones2011`). Contrastada el 2026-12-03 con
el manuscrito aceptado: las fórmulas del flujo coinciden, y los autores las
proponen también para comparar mapas de cobertura completa. Además se prueban con
ejemplos calculados a mano y con la identidad D = Q + A. Las medidas ordinales son
criterio propio.

## Límites de lectura (declarados antes de ver resultados)

- **Desacuerdo no es error.** Sin referencia de severidad no se puede decir qué
  estrategia clasifica mejor los niveles; solo en cuánto y cómo difieren.
- **Las clases solo son comparables por su orden.** Los cortes de Otsu y KDE son
  separaciones estadísticas de la distribución; solo el **primer corte** se
  contrastó con una referencia externa (quemado / no quemado, ADR-0020 y
  ADR-0025). La ad hoc se calcula sobre toda la zona, con mucho terreno no
  quemado (ADR-0024), y la regional sobre perímetros: «baja» o «alta» puede no
  significar lo mismo en cada estrategia. Además, el dNBR internacional fusiona
  clases (omite el corte 0,44; ADR-0024).
- **Un solo evento** (enero de 2026) para los mapas; la estabilidad de los
  umbrales viene de los incendios de calibración.
- Los resultados **no cambian** umbrales, mapas ni decisiones anteriores.

## Registro de ejecución

- **Diseño:** commit `dc8d12e`. **Código y pruebas:** commit `21c2d13`
  (173 pruebas), escritos antes de ver cualquier resultado de esta etapa.
- **Ejecución:** 2026-12-01 21:41:38, desde `21c2d13` sin cambios pendientes
  (`results/processed/validacion/severidad/severidad_metadatos.json`).
- **Verificación:** un cálculo aparte desde los rásteres reprodujo los **16
  totales** (cuatro índices principales por par y método, todas las AOI y usos;
  diferencia máxima 1 × 10⁻¹⁶). **No** se recalcularon por AOI, por uso, las
  medidas ordinales ni la tabla de cortes.

## Resultado (2026-12-01)

Principal (dNBR y RdNBR con Otsu; forestal y otras; tres AOI; 1,9 millones de
píxeles, cobertura del 99 %). D = desacuerdo total, Q = de cantidad, A = de
asignación. «Dif. de clase» es la clase media del segundo mapa menos la del
primero.

| Índice | Par (primero, segundo) | D | Q | A | Discordantes de una clase | Dif. de clase |
|---|---|---|---|---|---|---|
| dNBR | regional, internacional | 15,7 % | 7,3 % | 8,4 % | 100 % | +0,16 |
| dNBR | regional, ad hoc | 18,8 % | 13,2 % | 5,5 % | 95,9 % | +0,14 |
| dNBR | internacional, ad hoc | 20,0 % | 11,1 % | 9,0 % | 100 % | −0,02 |
| RdNBR | regional, internacional | 30,6 % | 12,7 % | 17,8 % | 96,2 % | +0,32 |
| RdNBR | regional, ad hoc | 36,6 % | 29,5 % | 7,2 % | 98,9 % | +0,34 |
| RdNBR | internacional, ad hoc | 41,5 % | 25,9 % | 15,6 % | 100 % | +0,02 |

- **Casi todo el desacuerdo es de una sola clase**, y la regional asigna
  **menos severidad** que la internacional: sin quemar 69,2 % del área frente a
  62,0 % en dNBR, y 67,5 % frente a 55,0 % en RdNBR.
- En los píxeles quemados en alguno de los dos mapas, el desacuerdo es mucho
  mayor (dNBR 41–44 %; RdNBR 59–68 %), porque en el total domina el acuerdo en lo
  no quemado.
- **Cortes.** Los internacionales quedan **por debajo del Q1** regional en los
  seis cortes de RdNBR y en dos de tres de dNBR; solo el tercero de dNBR cae
  dentro del IQR. Nueve de los doce cortes regionales (dNBR y RdNBR con Otsu, dos
  estratos) son **inestables** (CV > 0,20); la desviación relativa máxima del
  leave-one-out es 8,4 %.
- **La ad hoc es la que más varía entre AOI.** Frente a la regional, el
  desacuerdo de RdNBR va de **10,4 % en AOI04 a 82,3 % en AOI01**; en AOI01 el
  primer corte ad hoc de RdNBR es **negativo** (−0,15 en forestal, −0,20 en
  otras), de modo que casi toda la zona sale como quemada. Los cortes ad hoc caen
  dentro del IQR regional sobre todo en AOI04. Esto es una **lectura posterior**
  que explica, como hipótesis respaldada por los cortes, la baja exactitud de la
  ad hoc en AOI01 (ADR-0016); no se verificó la causa del corte negativo.
- **Por uso:** el desacuerdo regional–ad hoc es mayor en «otras» (dNBR 39,9 %,
  RdNBR 58,4 %) que en forestal (10,1 % y 27,7 %).
- **KDE (sensibilidad):** regional–internacional da D de 26,1 % (dNBR) y 38,2 %
  (RdNBR). Los mapas ad hoc con KDE solo tienen clase en el **57 %** (dNBR) y
  **80 %** (RdNBR) del dominio, por lo que sus pares no son comparables con los
  principales.
- **BAI y MIRBI** (descriptivo): regional frente a ad hoc con Otsu, D de 12,4 % y
  56,1 %.

Estos números describen cuánto difieren las estrategias; **no indican cuál
acierta más en severidad**. Tablas completas, con las matrices de cruce y la
superficie por clase, en `results/tables/severidad_*.csv`.

## Consecuencias

- Se agrega la etapa 15 (reglas `compare_severity_thresholds` y
  `compare_severity_maps`), con parámetros en `comparacion_severidad` del config.
- Con esto el OE5 propuesto tiene sus tres componentes en el flujo.

**Pendientes**
- ~~Verificar Pontius y Millones (2011) y crear su clave BibTeX~~ Hecho el
  2026-12-03.
- Validación del profesor guía.

## Referencias

- Pontius, R. G. y Millones, M. (2011). Death to Kappa: birth of quantity
  disagreement and allocation disagreement for accuracy assessment.
  *International Journal of Remote Sensing*, 32(15), 4407–4429.
  https://doi.org/10.1080/01431161.2011.552923
