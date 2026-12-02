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
(2011) [POR VERIFICAR]: no se pudo leer el artículo; las fórmulas se prueban con
ejemplos calculados a mano y con la identidad D = Q + A. La clave BibTeX no
existe aún (no se modifica `referencias.bib` sin pedirlo). Las medidas ordinales
son criterio propio.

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

## Consecuencias

- Se agrega la etapa 15 (reglas `compare_severity_thresholds` y
  `compare_severity_maps`), con parámetros en `comparacion_severidad` del config.
- Con esto el OE5 propuesto tiene sus tres componentes en el flujo.

**Pendientes**
- Verificar Pontius y Millones (2011) y crear su clave BibTeX (permiso del
  usuario).
- Validación del profesor guía.

## Referencias

- Pontius, R. G. y Millones, M. (2011). Death to Kappa: birth of quantity
  disagreement and allocation disagreement for accuracy assessment.
  *International Journal of Remote Sensing*, 32(15), 4407–4429. [POR VERIFICAR]
