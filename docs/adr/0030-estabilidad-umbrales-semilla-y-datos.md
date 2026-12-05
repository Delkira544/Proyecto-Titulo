# ADR-0030: Medir en el flujo la estabilidad de los umbrales regionales ante la semilla y los datos

| Campo | Valor |
|---|---|
| **Estado** | Aceptado (usuario, 2026-12-01); pendiente del profesor guía |
| **Fecha** | 2026-12-01 |
| **Origen** | Pendiente del ADR-0027: incorporar al flujo la evidencia de estabilidad |
| **Relacionado con** | ADR-0006, ADR-0022, ADR-0023, ADR-0027 |

## Contexto

El ADR-0027 basa las conclusiones regionales en Otsu apoyándose en dos pruebas
hechas con scripts exploratorios que Git ignora: el efecto de la semilla en el
KDE y el efecto de quitar el 10 % de los píxeles. Esas cifras no se reproducen
desde un clon (`CLAUDE.md` §6 y §9). Este registro fija, **antes de ejecutarlas**,
cómo se repiten dentro del flujo. No cambia el método base ni los umbrales.

## Decisión

Una regla nueva (etapa 16) repite el cálculo de la etapa 07 (mismas combinaciones
multimodales, mismo recorte, Otsu y KDE con los mismos parámetros) y mide cuánto
se mueve el umbral regional.

- **Prueba de semilla.** 20 semillas consecutivas desde `semilla_aleatoria`. Solo
  el KDE depende de la semilla; Otsu no se repite.
- **Prueba de datos.** 10 repeticiones; en cada una se conserva al azar el 90 % de
  los píxeles de cada combinación (antes del recorte por percentiles) y se
  calculan Otsu y KDE con la semilla del config. La submuestra de cada
  repetición se sortea con `seed_for(semilla, clave, repetición, incendio,
  estrato, índice)`.
- **Umbral regional.** Mediana entre incendios con umbral válido, por estrato,
  índice, método y corte. A diferencia de la etapa 09, **no se exige un mínimo de
  incendios**, para que lo urbano se pueda reportar; la tabla informa cuántos
  incendios aporta cada unidad.
- **Medida.** Cambio relativo = (máximo − mínimo) / |mediana| del umbral regional
  entre repeticiones, como en el ADR-0027. Un corte es **sensible** si supera
  0,10 (criterio del ADR-0027, sin fuente académica).
- **Ámbitos.** Principal: forestal y «otras» (24 cortes por método). El urbano
  se reporta aparte.
- **Salidas.** `estabilidad_semilla.csv`, `estabilidad_datos.csv` y
  `estabilidad_resumen.csv` (cortes, mediana, percentil 90 y máximo del cambio, y
  número de cortes sensibles), con metadatos de ejecución.

**Lo que no entra al flujo.** Las variantes de KDE comparadas en el ADR-0027
(100 000 píxeles, todos los píxeles, consenso de 20 semillas, rejilla y factores)
siguen siendo evidencia exploratoria: no cambian ningún umbral.

## Cómo se lee (declarado antes de ejecutar)

- **No cambia ninguna decisión.** El ADR-0027 ya se tomó; las cifras nuevas se
  reportan aunque no coincidan con las exploratorias (que usaron un KDE agrupado
  en 4096 intervalos y otras submuestras).
- **Quitar píxeles al azar subestima la variación real**, porque los vecinos se
  parecen. Es una medida de sensibilidad, no un intervalo de confianza.
- **Estable no significa exacto**; no hay referencia de exactitud de umbrales.

## Registro de ejecución

- **Diseño:** commit `555a42e`. **Código y pruebas:** commit `629e0c8` (178 pruebas),
  antes de ver resultados.
- **Ejecución:** 2026-12-02, 56 minutos con 8 núcleos, desde `629e0c8` sin
  cambios pendientes. Una primera ejecución se interrumpió por un reinicio del
  equipo y no dejó resultados; se repitió completa. La semilla 0 reproduce el
  umbral regional del flujo (24 cortes; diferencia máxima 3 × 10⁻¹⁴).
- **Resultado:** ver el ADR-0027, «Reproducción en el flujo». No se contradijo
  ninguna cifra exploratoria de forma relevante.

## Consecuencias

- Cierra el pendiente del ADR-0027 sobre incorporar la prueba al flujo para las
  dos pruebas centrales; las variantes de KDE quedan exploratorias.
- Costo: unas 30 repeticiones de la etapa 07 (cada una unos 90 s con 4 núcleos).
