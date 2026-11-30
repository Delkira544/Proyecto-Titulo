# ADR-0016: Criterios de decisión mediante McNemar, superioridad y equivalencia

| Campo | Valor |
|---|---|
| **Estado** | Aceptado. Δ = 0,05 fijado y aprobado por el usuario el 2026-11-30; validación del profesor guía **pendiente** |
| **Fecha** | 2026-09-29 |
| **Origen** | Revisión posterior a la Fase 1 |
| **Relacionado con** | RF-15, RNF-05, OE4, ADR-0013, ADR-0015 |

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
   múltiples.**

## Decisión

Se adopta la opción 3, con los siguientes criterios, fijados antes del
análisis y registrados en la configuración (RNF-05):

- **Prueba:** McNemar entre pares de estrategias sobre la muestra común
  (ADR-0013).
- **Nivel de significancia:** α = 0,05, con corrección de Holm por
  comparaciones múltiples.
- **Superioridad:** el umbral regional supera al internacional en una
  combinación si el intervalo de confianza del 95 % de la diferencia de
  exactitud global excluye el cero a favor del regional, y la prueba de
  McNemar es significativa tras la corrección.
- **Equivalencia:** el umbral regional es equivalente al ad hoc si el
  intervalo de confianza de la diferencia queda completamente dentro de
  (−Δ, +Δ).
- **Margen de equivalencia Δ = 0,05** (5 puntos porcentuales de exactitud
  global). Es **criterio propio** del proyecto; su justificación está abajo.

Este registro debe quedar con commit **antes de ejecutar la evaluación de
exactitud**; la fecha del commit lo acredita. Δ no se cambia después de conocer
resultados.

## Justificación de Δ = 0,05 (actualización 2026-11-30)

### Qué significa

La estrategia regional se declara equivalente a la ad hoc solo si **todo** el
intervalo de confianza del 95 % de la diferencia de exactitud global queda dentro
de (−0,05; +0,05). No basta con que la diferencia observada sea menor que 0,05, ni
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

Se conserva el intervalo del 95 %. De las dos pruebas unilaterales descritas por
Foody (2009, p. 1660) se deduce que α = 0,05 por lado correspondería a un
intervalo del 90 % (deducción propia). Exigir el 95 % es **más conservador**
para declarar equivalencia.

## Consecuencias

**Positivas**
- Las dos preguntas del objetivo general quedan respondidas con criterios
  explícitos y definidos antes de conocer los resultados.

**Negativas**
- La corrección por comparaciones múltiples reduce la potencia estadística
  en cada comparación individual.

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
- Revisar la prueba de McNemar: Foody (2004, 2009) la presenta o discute
  suponiendo muestreo aleatorio simple y la muestra del ADR-0013 es
  estratificada. **No se ha cambiado** la decisión.
- Verificar Holm (1979) y la fórmula del tamaño de muestra.

## Referencias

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
  *Scandinavian Journal of Statistics*, 6(2), 65–70.
  *(verificar antes de citar)*
