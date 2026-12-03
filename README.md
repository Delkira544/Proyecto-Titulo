# Clasificación de severidad de daño post-incendio en Biobío

Transferibilidad de umbrales de severidad de incendios al Biobío, Chile, con
Sentinel-2 L2A. Se comparan tres estrategias de umbral: internacional (Key y
Benson, 2006; Miller y Thode, 2007), regional calibrada con incendios 2020–2025 y
ad hoc, derivada del propio evento de enero de 2026. El enfoque es solo por
umbrales, sin aprendizaje automático.

- [Backlog en GitHub](https://github.com/users/Delkira544/projects/2)
- Decisiones de diseño: [`docs/adr/`](./docs/adr/README.md)
- Visión y requisitos: [`docs/`](./docs/00-vision-alcance.md)

## Estado

| Parte | Estado |
|---|---|
| Ingesta, catálogo y revisión de nubosidad | Implementado |
| Índices y estratos, calibración y evento | Implementado |
| Estadística, multimodalidad y umbrales (Otsu y KDE) | Implementado |
| Umbral regional y estabilidad dejando un incendio fuera | Implementado |
| Mapas de severidad del evento con las tres estrategias | Implementado |
| Contraste del primer corte con la zona no quemada (solo informa) | Implementado |
| Muestra de validación: dominios, tamaño y sorteo (ADR-0028) | Implementado |
| Etiquetado de la muestra y exactitudes contra EMSR859 | Implementado |
| Comparación estadística entre estrategias (decisiones y McNemar) | Implementado |
| Comparación de la severidad entre estrategias (cortes y desacuerdo entre mapas, [ADR-0029](./docs/adr/0029-desacuerdo-entre-mapas-de-severidad.md)) | Implementado |

La **exactitud** de cada mapa contra EMSR859 y las **decisiones** entre
estrategias se calcularon el 2026-11-30 (etapas 13 y 14; tablas
`results/tables/exactitud_*.csv` y `comparacion_*.csv`), con reglas fijadas antes
de evaluar ([ADR-0016](./docs/adr/0016-criterios-de-decision-estadistica.md),
Δ = 0,05, pendiente del profesor guía). El resumen, con sus sensibilidades y
límites, está en ese registro. Son medidas de concordancia con una estimación, no
con verdad de terreno (ADR-0007), y **no cubren lo urbano** ni las demás zonas
fuera del marco común
([ADR-0028](./docs/adr/0028-diseno-muestra-bordes-semilla.md)). Después de ver
resultados no se ajustan umbrales ni parámetros
([ADR-0025](./docs/adr/0025-contraste-no-quemado-del-corte-1.md)).

Según el [ADR-0027](./docs/adr/0027-otsu-base-umbral-regional.md), las
conclusiones de la estrategia regional se basan en Otsu, y KDE se reporta como
análisis de sensibilidad. Falta la validación del profesor guía.

El [ADR-0026](./docs/adr/0026-bai-mirbi-exploratorios-en-severidad.md), sobre el
alcance de BAI y MIRBI en severidad, está **propuesto** y no está vigente.

Los parámetros están en [`config/config.yaml`](./config/config.yaml), validados
con `config/config.schema.yaml`. Los marcados `PROVISORIO` no están cerrados.

## Requisitos

- **Python 3.14.7** (`pyproject.toml` exige `==3.14.*`; la versión usada queda en
  `.python-version`).
- [`uv`](https://docs.astral.sh/uv/), que crea el `.venv` y fija las dependencias.
  **No se usa conda.** El
  [ADR-0018](./docs/adr/0018-snakemake-gestor-flujo-trabajo.md) todavía menciona
  entornos conda por regla y no se ha enmendado.
- Para las reglas que usan Google Earth Engine:
  - credenciales guardadas fuera del repositorio (`earthengine authenticate`);
  - la variable de entorno `EARTHENGINE_PROJECT` con el proyecto de Earth Engine.

## Datos de entrada

Van en `resources/raw/`, fuera de Git y sin modificar. La copia local usada pesa
cerca de 2,5 GB.

| Ruta | Contenido |
|---|---|
| `resources/raw/conaf/incendios/<temporada>/` | Perímetros de CONAF, un `.shp` por temporada, de 2019_2020 a 2024_2025 |
| `resources/raw/conaf/incendios_points/` | Puntos de inicio; solo completan fechas faltantes |
| `resources/raw/conaf/sit/sit_2024_biobio.shp` | Catastro de uso de suelo |
| `resources/raw/EMSR859/AOI01` a `AOI04` | Productos *Grading* de Copernicus EMS |
| `resources/raw/limites_chile/Regiones/Regional.shp` | Límites regionales |

Los archivos compañeros de cada shapefile también son necesarios. La procedencia
declarada está en `config/config.yaml` (`fuentes_raw`) y el flujo la escribe, con
la suma `sha256` de cada archivo, en `resources/external_meta/manifest.tsv`.
Algunos datos de procedencia los indicó el usuario y no están confirmados por la
institución; ver los comentarios del config.

Los perímetros de CONAF **solo delimitan** los incendios; no son referencia de
exactitud. El evento de enero de 2026 no tiene perímetro de CONAF: su zona se
construye con las áreas de interés de EMSR859 recortadas al Biobío (AOI01, AOI03
y AOI04; AOI02 queda fuera de la región).

## Instalación

Con los datos ya en su lugar (el último paso simula el flujo y necesita
encontrarlos), y sin un `.venv` previo:

```bash
python3 workflow/scripts/00_setup_env.py
```

El script ejecuta `uv sync --locked`, comprueba que el entorno coincide con
`uv.lock` y hace una simulación del flujo. Las dependencias se agregan con
`uv add`.

> **Verificado el 2026-12-01** en un clon de Git sin `.venv`: `00_setup_env.py`
> creó el entorno con `uv sync --locked` (Python 3.14.7), y pasaron las 173
> pruebas, `ruff` y `burnsev.env_check`. Si copias `results/` al clon, la
> simulación final del script puede fallar con `ProtectedOutputException`
> (`draw_validation_sample` tiene salida protegida y un clon deja los archivos
> versionados con fecha más nueva que los resultados). En un clon sin `results/`
> no ocurre; si copiaste resultados, antes de ejecutar ajusta las fechas de los
> archivos versionados o borra esa salida.

## Ejecución

Todo resultado se produce con Snakemake, desde la raíz del repositorio. Primero
la simulación, que no ejecuta reglas:

```bash
uv run snakemake -n --cores 1
```

Después, la ejecución:

```bash
uv run snakemake --cores 4
```

> **Antes de ejecutar desde cero:** `results/` no se versiona, así que el flujo
> vuelve a consultar y descargar desde Earth Engine. Revisa la simulación. Los
> resultados remotos pueden cambiar si se actualiza la colección. En la copia
> local, `results/` ocupa unos 223 MB; no es una medición del tráfico de descarga.

**Reproducción completa verificada (2026-12-01).** En un clon sin `results/` y
con solo los datos crudos de `resources/raw/`, `uv run snakemake --cores 8`
ejecutó las 208 tareas, incluidas las consultas y descargas de Earth Engine, sin
errores y en unos 43 minutos (la descarga fue de unos 100 MB). De 326 archivos
comparados con los resultados originales, 309 son idénticos byte a byte: los 200
rásteres de índices y estratos, la muestra de validación (`sha256` igual) y todas
las tablas de umbrales, exactitud, comparación y severidad. Los 17 distintos son
ruido de aritmética de punto flotante en las estadísticas de nubosidad de 9
escenas (diferencias en la cifra 16 o 17), lo que cambia los bytes de dos
tablas derivadas, el contenido de 3 GeoPackages (que es igual, con metadatos
internos distintos) y los metadatos de ejecución (fecha y commit). Las
miniaturas y las capturas de `results/` no forman parte del objetivo por defecto.
Los resultados remotos pueden cambiar si Google actualiza la colección.

Las miniaturas de las escenas no forman parte del objetivo por defecto. Se piden
con las reglas `make_quicklooks` y `make_validation_quicklooks`.

## Etapas

| Etapa | Qué hace | Earth Engine | Salidas principales |
|---|---|---|---|
| 01 ingesta | Inventario, manifiesto y revisión de campos de EMSR859 | No | `manifest.tsv`, `inventario_shapefiles.csv`, `emsr859_spike_hu041.md` |
| 02 catálogo | Selecciona incendios de calibración y registra el motivo | No | `catalogo_incendios.csv`, `fires.tsv` |
| 03 escenas | Nubosidad dentro del perímetro y selección de escenas | Sí | `fires_usability.csv` |
| 04 índices | dNBR, RdNBR, BAI y MIRBI; estratos y suficiencia | Sí (exportación) | GeoTIFF por incendio, `suficiencia_estratos.csv` |
| 05 estadística | Valores de píxel, estadísticos y figuras | No | `valores_pixel.parquet`, `estadisticos_*.csv` |
| 06 multimodalidad | Pruebas de Silverman y dip, con BIC informativo | No | `multimodalidad_*.csv` |
| 07 umbrales | Otsu multinivel y mínimos de KDE por incendio | No | `umbrales_por_incendio.csv` |
| 08 validación | Zona del evento, nubosidad, índices y estratos | Sí | `fires_validacion.tsv`, GeoTIFF por AOI |
| 09 regional | Mediana entre incendios y estabilidad | No | `umbral_regional_*.csv` |
| 10 clasificación | Umbrales ad hoc y mapas de severidad | No | GeoTIFF de severidad, `severidad_conteo_clases.csv` |
| 11 contraste | Compara el primer corte con la zona no quemada | No | `contraste_no_quemado_*.csv` |
| 12 muestreo | Dominios interior y borde, tamaño, potencia y sorteo | No | `muestra_reparto.csv`, `muestra_potencia.csv`, `muestra_validacion.csv` |
| 13 exactitud | Umbrales de decisión (solo mapas), etiquetado de la muestra y exactitudes | No | `umbrales_decision.csv`, `exactitud_metricas.csv`, `exactitud_matrices.csv` |
| 14 comparación | Decisiones de superioridad y equivalencia, McNemar informativo y análisis descriptivos | No | `comparacion_decisiones.csv`, `comparacion_mcnemar.csv`, `comparacion_descriptiva.csv` |
| 15 severidad | Diferencia de cortes y desacuerdo entre los mapas de severidad de las estrategias (ADR-0029) | No | `severidad_umbrales_diferencias.csv`, `severidad_desacuerdo_mapas.csv`, `severidad_matrices_cruce.csv` |
| 16 estabilidad | Cambio del umbral regional con 20 semillas y con el 90 % de los píxeles (ADR-0030) | No | `estabilidad_semilla.csv`, `estabilidad_datos.csv`, `estabilidad_resumen.csv` |
| 17 informe | Tablas LaTeX, cifras en línea y la figura de exactitud del informe, generadas desde `results/tables/` (HU-05.2) | No | `results/tables/latex/cifras.tex`, `results/tables/latex/tablas/*.tex`, `exactitud_estrategias.png` |

La muestra (`results/processed/validacion/muestra/muestra_validacion.csv`) es una
salida **protegida** (solo lectura): no se vuelve a sortear salvo un error de
programación, que debe documentarse. Sus metadatos registran semilla, versión de
NumPy, commit y sumas `sha256`. No contiene etiquetas de referencia.

Las reglas de cada etapa están en `workflow/rules/NN_etapa.smk`.

En la última revisión de escenas registrada hay 40 incendios de calibración
usables y 2 excluidos, y las 3 AOI de validación son usables. Las cifras vigentes
están en `resources/external_meta/`.

## Estructura

| Carpeta | Contenido |
|---|---|
| `config/` | Parámetros, esquema de validación y alias de columnas |
| `workflow/` | `Snakefile`, reglas y scripts |
| `src/burnsev/` | Lógica reutilizable |
| `tests/` | Pruebas con `pytest` |
| `resources/raw/` | Datos externos (fuera de Git) |
| `resources/external_meta/` | Manifiesto y tablas de usabilidad (en Git) |
| `results/` | Salidas generadas (fuera de Git; no se editan a mano) |
| `logs/`, `benchmarks/` | Registros y tiempos (se generan al ejecutar) |
| `docs/` | Visión, requisitos y decisiones de diseño |
| `gee/` | Reservada; la lógica de Earth Engine está en `src/burnsev/` |

La calibración y la validación usan archivos y reglas separadas.
`tests/test_no_leakage.py` comprueba que la calibración no lea datos del evento.

## Comprobaciones

```bash
uv run ruff check
```

```bash
uv run ruff format --check
```

```bash
uv run pyright
```

```bash
uv check
```

```bash
uv run pytest
```

```bash
uv run snakemake -n --cores 1
```
