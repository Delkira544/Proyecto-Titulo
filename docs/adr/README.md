# Registro de decisiones de arquitectura (ADR)

Esta carpeta documenta las decisiones de diseño del proyecto de título
*Evaluación de la transferibilidad de umbrales de severidad de quemado al
paisaje de la región del Biobío*. Cada archivo registra una decisión, su
contexto, las alternativas consideradas, sus consecuencias y su respaldo
bibliográfico. La convención se define en el
[ADR-0001](0001-registrar-decisiones-con-adr.md).

## Índice

| N.º | Decisión | Estado | Fecha |
|---|---|---|---|
| [0001](0001-registrar-decisiones-con-adr.md) | Registrar las decisiones de diseño mediante ADR | Aceptado | 2026-09-29 |
| [0002](0002-umbralizacion-no-supervisada.md) | Clasificar la severidad mediante umbralización no supervisada | Aceptado | 2026-09-29 |
| [0003](0003-procesamiento-hibrido-gee-local.md) | Procesamiento híbrido entre Google Earth Engine y Python local | Aceptado | 2026-09-29 |
| [0004](0004-coleccion-armonizada-sentinel2.md) | Usar la colección armonizada de Sentinel-2 y fijar los identificadores de escena | Aceptado | 2026-09-29 |
| [0005](0005-evaluar-dnbr-y-rdnbr.md) | Evaluar dNBR y RdNBR sin preferir uno de antemano | Aceptado | 2026-09-29 |
| [0006](0006-otsu-y-kde-en-paralelo.md) | Aplicar umbralización multinivel de Otsu y KDE en paralelo | Aceptado | 2026-09-29 |
| [0007](0007-referencia-validacion-emsr859.md) | Usar el producto EMSR859 como referencia de validación | Aceptado | 2026-09-29 |
| [0008](0008-escenario-b-geocbi.md) | Escenario B: referencia mediante GeoCBI fotointerpretado | Reemplazado por ADR-0020 | 2026-09-29 |
| [0009](0009-prueba-multimodalidad-silverman.md) | Usar la prueba de Silverman como prueba principal de multimodalidad | Aceptado | 2026-09-29 |
| [0010](0010-contingencia-umbrales-percentiles.md) | Umbrales por percentiles como contingencia ante falta de multimodalidad | Propuesto (contingencia) | 2026-09-29 |
| [0011](0011-estratificacion-catastro-conaf.md) | Estratificar con el catastro de CONAF y usar sus polígonos solo como delimitadores | Aceptado | 2026-09-29 |
| [0012](0012-particion-temporal-datos.md) | Partición temporal de los datos con validación cruzada complementaria | Aceptado | 2026-09-29 |
| [0013](0013-muestreo-estratificado-comun.md) | Muestreo aleatorio estratificado común a las tres estrategias | Aceptado | 2026-09-29 |
| [0014](0014-unidad-analisis-correspondencia-clases.md) | Unidad de análisis y correspondencia de clases entre EMSR859 y severidad | Aceptado | 2026-09-29 |
| [0015](0015-metricas-de-exactitud.md) | Exactitudes global, de usuario y de productor como métricas principales | Aceptado | 2026-09-29 |
| [0016](0016-criterios-de-decision-estadistica.md) | Decidir superioridad y equivalencia con la diferencia ponderada y reportar McNemar como información | Aceptado | 2026-09-29 |
| [0017](0017-configuracion-fuente-unica.md) | Archivo de configuración como fuente única de parámetros y de la partición de datos | Aceptado | 2026-09-29 |
| [0018](0018-snakemake-gestor-flujo-trabajo.md) | Snakemake como gestor del flujo de trabajo, con entornos conda por regla | Aceptado | 2026-09-29 |
| [0019](0019-veredicto-multimodalidad-bic-informativo.md) | Veredicto de multimodalidad por Silverman y dip, con el BIC solo como información | Aceptado | 2026-10-29 |
| [0020](0020-validacion-binaria-emsr859.md) | Validar en el nivel de superficie quemada con EMSR859 y comparar la severidad sin referencia externa | Aceptado | 2026-10-29 |
| [0021](0021-crs-unico-epsg32719.md) | Adoptar EPSG:32719 (UTM 19S) como CRS único del proyecto | Aceptado | 2026-10-29 |
| [0022](0022-clases-y-alcance-calibracion-umbrales.md) | Número de clases y alcance de la calibración de umbrales | Aceptado | 2026-11-16 |
| [0023](0023-umbral-regional-mediana-loo.md) | Umbral regional por mediana y estabilidad con CV y leave-one-out | Aceptado | 2026-11-16 |
| [0024](0024-mapas-de-severidad-por-estrategia.md) | Mapas de severidad del evento por estrategia | Aceptado | 2026-11-17 |
| [0025](0025-contraste-no-quemado-del-corte-1.md) | Zona de cálculo, contraste del corte 1 con lo no quemado y Otsu de 2 clases | Aceptado | 2026-11-27 |
| [0026](0026-bai-mirbi-exploratorios-en-severidad.md) | Tratar como exploratorias las clases de severidad de BAI y MIRBI | Propuesto | 2026-11-27 |
| [0027](0027-otsu-base-umbral-regional.md) | Usar Otsu como base de las conclusiones regionales y KDE como análisis de sensibilidad | Aceptado | 2026-11-28 |
| [0028](0028-diseno-muestra-bordes-semilla.md) | Determinar el tamaño de muestra, la exclusión de bordes y la semilla con reglas fijadas antes de evaluar | Aceptado | 2026-11-30 |
| [0029](0029-desacuerdo-entre-mapas-de-severidad.md) | Comparar la severidad entre estrategias por diferencia de umbrales y desacuerdo entre mapas | Aceptado | 2026-12-01 |
| [0030](0030-estabilidad-umbrales-semilla-y-datos.md) | Medir en el flujo la estabilidad de los umbrales regionales ante la semilla y los datos | Aceptado | 2026-12-01 |

## Estados

- **Propuesto:** decisión definida pero pendiente de una verificación o de un
  parámetro. Los registros de contingencia permanecen en este estado hasta
  que se cumple su criterio de activación.
- **Aceptado:** decisión vigente. Su contenido no se modifica.
- **Obsoleto:** decisión que dejó de aplicarse sin ser reemplazada.
- **Reemplazado por ADR-XXXX:** decisión sustituida por un registro
  posterior.

## Cómo agregar un registro

1. Copiar [`0000-plantilla.md`](0000-plantilla.md) con el siguiente número
   disponible: `NNNN-titulo-en-minusculas.md`.
2. Completar todas las secciones. El contexto se redacta sin adelantar la
   decisión.
3. Si reemplaza una decisión anterior, cambiar solo el estado del registro
   antiguo a *Reemplazado por ADR-NNNN*.
4. Agregar la fila correspondiente a este índice.
5. Hacer commit con el prefijo `docs(adr):`, por ejemplo:
   `docs(adr): registrar ADR-0019 cambio de referencia de validación`.

## Nota sobre las fechas

Los registros 0001 a 0018 se redactaron en la misma fecha. Los que indican
"registrado retroactivamente" documentan decisiones tomadas durante la
Fase 1; su fecha corresponde a la redacción del registro y no a la de la
decisión original.
