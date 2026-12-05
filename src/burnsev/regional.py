"""Umbral regional calibrado: consolidación por mediana y estabilidad (HU-02.2).

Agrega los umbrales por incendio de la etapa 07 en un umbral regional por unidad
(índice, estrato, método, corte) y mide su dispersión entre incendios:

- mediana, cuartiles e IQR (rango intercuartílico, Q3 - Q1, con interpolación
  lineal de ``numpy.percentile``);
- coeficiente de variación CV = desviación estándar muestral (ddof = 1) / |media|;
- apoyo robusto IQR / |mediana|, útil cuando la media se acerca a 0 y el CV se infla.

La estabilidad se juzga con CV <= ``cv_max``. La validación cruzada dejando un
incendio fuera (leave-one-out, ADR-0012) recalcula la mediana sin cada incendio.
Todo es determinista (sin azar) y se maneja en la escala original de cada índice.
Los métodos Otsu y KDE se consolidan por separado: este módulo no elige entre ellos.
"""

from typing import Any, Final

import numpy as np
import pandas as pd

from burnsev.thresholds import ESTADO_OK

ESTADO_ESTABLE: Final = "estable"
ESTADO_INESTABLE: Final = "inestable"
ESTADO_INSUFICIENTE: Final = "insuficiente"

UNIT_KEYS: Final = ["indice", "estrato", "metodo", "corte_k"]
COMBO_KEYS: Final = ["indice", "estrato", "metodo"]
REQUIRED_COLUMNS: Final = {*UNIT_KEYS, "fire_id", "umbral", "estado"}


def _check_columns(df: pd.DataFrame) -> None:
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Faltan columnas en la tabla de umbrales: {sorted(missing)}")


def _label(keys: list[str], key: Any) -> dict[str, Any]:
    """Etiqueta de un grupo de ``groupby`` como diccionario clave -> valor."""
    return dict(zip(keys, key, strict=True))


def _valid_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Filas con umbral calculado (estado ok y valor finito)."""
    ok = df[(df["estado"] == ESTADO_OK) & np.isfinite(df["umbral"])]
    return pd.DataFrame(ok).reset_index(drop=True)


def summarize_thresholds(
    df: pd.DataFrame, *, min_fires: int, cv_max: float
) -> pd.DataFrame:
    """Mediana, IQR y CV entre incendios por unidad (índice, estrato, método, corte).

    Parámetros:
        df: tabla larga de ``umbrales_por_incendio`` (columnas ``fire_id``,
            ``indice``, ``estrato``, ``metodo``, ``corte_k``, ``umbral``, ``estado``).
        min_fires: mínimo de incendios con umbral para calcular IQR y CV (>= 2).
        cv_max: CV máximo admitido para llamar «estable» a la unidad (> 0).

    Devuelve una fila por unidad con ``n_incendios`` (con umbral ``ok``),
    ``n_no_alcanzado``, ``mediana``, ``q1``, ``q3``, ``iqr``, ``media``, ``sd``,
    ``cv``, ``iqr_rel`` y ``estado_corte``. Con menos de ``min_fires`` incendios la
    unidad queda ``insuficiente`` y sus estadísticos son NaN: no se rellenan.
    Un CV indefinido (media 0) no cumple el criterio y queda ``inestable``.
    """
    _check_columns(df)
    if min_fires < 2:
        raise ValueError("min_fires debe ser al menos 2 (el CV usa ddof = 1)")
    if cv_max <= 0:
        raise ValueError("cv_max debe ser positivo")

    rows = []
    for key, group in df.groupby(UNIT_KEYS):
        unit = _label(UNIT_KEYS, key)
        values = _valid_rows(group)["umbral"].to_numpy()
        row: dict[str, Any] = {
            **unit,
            "n_incendios": int(values.size),
            "n_no_alcanzado": int((group["estado"] != ESTADO_OK).sum()),
        }
        stats = dict.fromkeys(
            ["mediana", "q1", "q3", "iqr", "media", "sd", "cv", "iqr_rel"], np.nan
        )
        if values.size >= min_fires:
            q1, med, q3 = np.percentile(values, [25, 50, 75])
            mean = float(values.mean())
            sd = float(values.std(ddof=1))
            stats.update(
                mediana=float(med),
                q1=float(q1),
                q3=float(q3),
                iqr=float(q3 - q1),
                media=mean,
                sd=sd,
                cv=sd / abs(mean) if mean != 0 else np.nan,
                iqr_rel=float((q3 - q1) / abs(med)) if med != 0 else np.nan,
            )
            estable = bool(stats["cv"] <= cv_max)  # NaN -> False -> inestable
            row["estado_corte"] = ESTADO_ESTABLE if estable else ESTADO_INESTABLE
        else:
            row["estado_corte"] = ESTADO_INSUFICIENTE
        rows.append({**row, **stats})
    columns = [
        *UNIT_KEYS,
        "n_incendios",
        "n_no_alcanzado",
        "mediana",
        "q1",
        "q3",
        "iqr",
        "media",
        "sd",
        "cv",
        "iqr_rel",
        "estado_corte",
    ]
    return pd.DataFrame(rows, columns=columns)


def aggregate_combination(summary: pd.DataFrame) -> pd.DataFrame:
    """Estado por combinación (índice, estrato, método) a partir de sus cortes.

    Es ``estable`` solo si todos los cortes lo son; ``insuficiente`` si alguno no
    tiene incendios suficientes (no se juzga con datos faltantes); ``inestable``
    en los demás casos. Añade el CV máximo de los cortes y los cortes inestables.
    """
    rows = []
    for key, group in summary.groupby(COMBO_KEYS):
        states = set(group["estado_corte"])
        if ESTADO_INSUFICIENTE in states:
            state = ESTADO_INSUFICIENTE
        elif states == {ESTADO_ESTABLE}:
            state = ESTADO_ESTABLE
        else:
            state = ESTADO_INESTABLE
        bad = group.loc[group["estado_corte"] == ESTADO_INESTABLE, "corte_k"]
        cv = group["cv"].to_numpy(dtype=float)
        rows.append(
            {
                **_label(COMBO_KEYS, key),
                "n_cortes": len(group),
                "n_incendios_min": int(group["n_incendios"].to_numpy().min()),
                "cv_max_cortes": float(np.nanmax(cv))
                if np.isfinite(cv).any()
                else np.nan,
                "cortes_inestables": ",".join(str(int(k)) for k in sorted(bad)),
                "estado": state,
            }
        )
    return pd.DataFrame(rows)


def leave_one_out(
    df: pd.DataFrame, *, min_fires: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validación dejando un incendio fuera sobre la mediana de cada unidad.

    Para cada unidad con al menos ``min_fires`` incendios y cada incendio i, calcula
    la mediana de los demás. Devuelve ``(iteraciones, resumen)``:

    - iteraciones: una fila por unidad e incendio omitido, con la mediana sin él,
      su desviación respecto a la mediana completa (absoluta y relativa) y
      ``orden_conservado`` (si ``corte 1 < corte 2 < ...`` se mantiene en esa
      iteración; verificación de coherencia, no corrección).
    - resumen: una fila por unidad con el rango de medianas, la desviación máxima,
      el incendio más influyente y las iteraciones con el orden roto.
    """
    _check_columns(df)
    if min_fires < 2:
        raise ValueError("min_fires debe ser al menos 2 (se necesita n - 1 >= 1)")
    valid = _valid_rows(df)
    iter_rows = []
    for key, group in valid.groupby(UNIT_KEYS):
        if len(group) < min_fires:
            continue
        unit = _label(UNIT_KEYS, key)
        full = float(np.median(group["umbral"]))
        for fire in sorted(group["fire_id"]):
            rest = group.loc[group["fire_id"] != fire, "umbral"]
            med = float(np.median(rest))
            iter_rows.append(
                {
                    **unit,
                    "fire_omitido": fire,
                    "n_restantes": int(len(rest)),
                    "mediana_completa": full,
                    "mediana_sin": med,
                    "desviacion_abs": med - full,
                    "desviacion_rel": (med - full) / abs(full) if full != 0 else np.nan,
                }
            )
    iterations = pd.DataFrame(
        iter_rows,
        columns=[
            *UNIT_KEYS,
            "fire_omitido",
            "n_restantes",
            "mediana_completa",
            "mediana_sin",
            "desviacion_abs",
            "desviacion_rel",
        ],
    )
    if iterations.empty:
        iterations["orden_conservado"] = pd.Series(dtype=bool)
        return iterations, pd.DataFrame(
            columns=[
                *UNIT_KEYS,
                "n_iteraciones",
                "mediana_completa",
                "loo_min",
                "loo_max",
                "rango_loo",
                "desv_abs_max",
                "desv_rel_max",
                "fire_mas_influyente",
                "iteraciones_orden_roto",
            ]
        )

    ordered = iterations.sort_values([*COMBO_KEYS, "fire_omitido", "corte_k"])
    order_ok = pd.DataFrame(
        [
            {
                **_label([*COMBO_KEYS, "fire_omitido"], key),
                "orden_conservado": bool(
                    np.all(np.diff(g["mediana_sin"].to_numpy()) > 0)
                ),
            }
            for key, g in ordered.groupby([*COMBO_KEYS, "fire_omitido"])
        ]
    )
    iterations = iterations.merge(order_ok, on=[*COMBO_KEYS, "fire_omitido"])

    summary_rows = []
    for key, g in iterations.groupby(UNIT_KEYS):
        sin = g["mediana_sin"].to_numpy(dtype=float)
        dev = np.abs(g["desviacion_abs"].to_numpy(dtype=float))
        dev_rel = np.abs(g["desviacion_rel"].to_numpy(dtype=float))
        omitidos = g["fire_omitido"].to_numpy()
        summary_rows.append(
            {
                **_label(UNIT_KEYS, key),
                "n_iteraciones": len(g),
                "mediana_completa": float(g["mediana_completa"].to_numpy()[0]),
                "loo_min": float(sin.min()),
                "loo_max": float(sin.max()),
                "rango_loo": float(sin.max() - sin.min()),
                "desv_abs_max": float(dev.max()),
                "desv_rel_max": float(np.nanmax(dev_rel))
                if np.isfinite(dev_rel).any()
                else np.nan,
                "fire_mas_influyente": str(omitidos[int(dev.argmax())]),
                "iteraciones_orden_roto": int(
                    (~g["orden_conservado"].to_numpy(dtype=bool)).sum()
                ),
            }
        )
    return iterations, pd.DataFrame(summary_rows)
