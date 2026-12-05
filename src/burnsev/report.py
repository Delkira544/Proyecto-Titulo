# pyright: reportAttributeAccessIssue=false, reportCallIssue=false, reportArgumentType=false
# (acceso dinámico a columnas de pandas en filas de ``itertuples``/``iloc``)
"""Tablas y cifras LaTeX del informe, generadas desde ``results/tables/``.

Ninguna cifra del texto se escribe a mano: las tablas son fragmentos ``tabular``
(``booktabs``) y las cifras citadas en la prosa son macros ``\\cifraNombre``
definidas en un archivo generado por el flujo. Todas las funciones son puras y
reciben las tablas del flujo como ``DataFrame``.

Convención: proporciones en [0, 1] se muestran como porcentajes o como puntos
porcentuales, con coma decimal.
"""

import re
from collections.abc import Mapping, Sequence
from typing import Final

import numpy as np
import pandas as pd

STRATEGIES: Final = {
    "internacional": "Internacional",
    "regional": "Regional",
    "adhoc": "Ad hoc",
}
INDEX_NAMES: Final = {"dnbr": "dNBR", "rdnbr": "RdNBR"}
MACRO_NAME: Final = re.compile(r"^[A-Za-z]+$")
DASH: Final = "--"


def num(value: float | None, digits: int = 1, *, scale: float = 1.0) -> str:
    """Número con coma decimal; ``--`` si no es finito. ``scale`` multiplica antes."""
    if value is None or not np.isfinite(value):
        return DASH
    text = f"{float(value) * scale:.{digits}f}".replace(".", ",")
    return text.replace("-", "$-$")


def percent(value: float, digits: int = 1) -> str:
    """Proporción en [0, 1] como porcentaje sin el signo %."""
    return num(value, digits, scale=100.0)


def interval(low: float, high: float, digits: int = 1, *, scale: float = 100.0) -> str:
    """Intervalo ``[a; b]`` con coma decimal."""
    return f"[{num(low, digits, scale=scale)};\\,{num(high, digits, scale=scale)}]"


def p_value(p: float | None) -> str:
    """Valor p en notación compacta: ``$<10^{-k}$`` o decimal si es mayor."""
    if p is None or not np.isfinite(p):
        return DASH
    if p >= 0.001:
        return num(p, 3)
    if p <= 0:  # el valor p se perdió por desbordamiento inferior
        return "$<10^{-300}$"
    return f"$<10^{{{int(np.ceil(np.log10(p)))}}}$"  # cota superior estricta


def tabular(header: Sequence[str], rows: Sequence[Sequence[str]], align: str) -> str:
    """Fragmento ``tabular`` con ``booktabs``.

    Raises:
        ValueError: si una fila no tiene tantas celdas como el encabezado.
    """
    if len(align) != len(header):
        raise ValueError("La alineación debe tener una letra por columna")
    for row in rows:
        if len(row) != len(header):
            raise ValueError(f"Fila con {len(row)} celdas y {len(header)} columnas")
    body = [" & ".join(header) + " \\\\", "\\midrule"]
    body += [" & ".join(row) + " \\\\" for row in rows]
    return (
        f"\\begin{{tabular}}{{{align}}}\n\\toprule\n"
        + "\n".join(body)
        + "\n\\bottomrule\n\\end{tabular}\n"
    )


def _pick(frame: pd.DataFrame, **query) -> pd.Series:
    """La única fila que cumple la consulta; falla si hay 0 o más de 1."""
    mask = pd.Series(True, index=frame.index)
    for key, value in query.items():
        mask &= frame[key] == value
    found = frame[mask]
    if len(found) != 1:
        raise ValueError(f"Se esperaba 1 fila para {query} y hay {len(found)}")
    return found.iloc[0]


def principal_metrics(metrics: pd.DataFrame) -> pd.DataFrame:
    """Exactitudes del grupo principal, con borde de 1 píxel (análisis principal)."""
    sel = (metrics["grupo"] == "principal") & (metrics["analisis"] == "principal")
    return pd.DataFrame(metrics[sel])


def table_cuts(differences: pd.DataFrame) -> str:
    """Cortes internacional y regional (mediana, Q1-Q3, CV) por índice y estrato."""
    first = differences["fire_id"].min()  # el corte regional no depende del AOI
    part = differences[
        (differences["fire_id"] == first)
        & (differences["metodo"] == "otsu_multinivel")
        & differences["indice"].isin(INDEX_NAMES)
        & differences["estrato"].isin(["forestal", "otras"])
    ].sort_values(["indice", "estrato", "corte_k"])
    rows = [
        [
            INDEX_NAMES[r.indice],
            r.estrato.capitalize(),
            str(int(r.corte_k)),
            num(r.corte_internacional, 3),
            num(r.corte_regional, 3),
            f"[{num(r.regional_q1, 3)};\\,{num(r.regional_q3, 3)}]",
            num(r.regional_cv, 2),
            str(r.estado_regional).capitalize(),
        ]
        for r in part.itertuples()
    ]
    head = [
        "Índice",
        "Estrato",
        "Corte",
        "Internac.",
        "Regional",
        "Q1--Q3",
        "CV",
        "Estado",
    ]
    return tabular(head, rows, "llcrrcrl")


def table_sample(allocation: pd.DataFrame) -> str:
    """Reparto de la muestra por AOI y uso de suelo, con totales."""
    # registros como diccionarios: las columnas quedan accesibles para el tipado
    records = allocation.sort_values(["aoi", "uso"]).to_dict("records")
    rows = [
        [
            str(r["aoi"]),
            str(r["uso"]).capitalize(),
            f"{int(r['N']):,}".replace(",", "\\,"),
            str(int(r["n"])),
            f"{int(r['N_borde']):,}".replace(",", "\\,"),
            str(int(r["n_borde"])),
        ]
        for r in records
    ]
    total = allocation[["N", "n", "N_borde", "n_borde"]].sum()
    rows.append(
        [
            "Total",
            "",
            f"{int(total['N']):,}".replace(",", "\\,"),
            str(int(total["n"])),
            f"{int(total['N_borde']):,}".replace(",", "\\,"),
            str(int(total["n_borde"])),
        ]
    )
    head = [
        "AOI",
        "Uso",
        "Píxeles int.",
        "Puntos int.",
        "Píxeles borde",
        "Puntos borde",
    ]
    return tabular(head, rows, "llrrrr")


def table_accuracy(metrics: pd.DataFrame) -> str:
    """Exactitud global, de usuario y de productor (quemado) y Kappa, por mapa."""
    main = principal_metrics(metrics)
    main = main[(main["aoi"] == "todas") & (main["uso"] == "todos")]
    rows = []
    for index, label in INDEX_NAMES.items():
        for strategy, name in STRATEGIES.items():
            sub = main[(main["indice"] == index) & (main["estrategia"] == strategy)]
            glob = _pick(sub, metrica="exactitud_global")
            user = _pick(sub, metrica="exactitud_usuario", clase="quemado")
            prod = _pick(sub, metrica="exactitud_productor", clase="quemado")
            kappa = _pick(sub, metrica="kappa")
            rows.append(
                [
                    label,
                    name,
                    f"{percent(glob.valor)}\\;{interval(glob.ic_inf, glob.ic_sup)}",
                    f"{percent(user.valor)}\\;{interval(user.ic_inf, user.ic_sup)}",
                    f"{percent(prod.valor)}\\;{interval(prod.ic_inf, prod.ic_sup)}",
                    num(kappa.valor, 2),
                ]
            )
    head = [
        "Índice",
        "Estrategia",
        "Global (\\%)",
        "Usuario quemado (\\%)",
        "Productor quemado (\\%)",
        "Kappa",
    ]
    return tabular(head, rows, "llcccr")


COMPARISONS: Final = {
    "regional_vs_internacional": "Regional frente a internacional",
    "regional_vs_ad_hoc": "Regional frente a ad hoc",
}
DECISIONS: Final = {
    "demostrada": "Demostrada",
    "en_el_limite": "En el límite",
    "no_demostrada": "No demostrada",
}


def table_decisions(decisions: pd.DataFrame) -> str:
    """Diferencia de exactitud ponderada, intervalo, valor p ajustado y decisión."""
    rows = []
    for index, label in INDEX_NAMES.items():
        for key, name in COMPARISONS.items():
            r = _pick(decisions, indice=index, comparacion=key)
            kind = "Superioridad" if r.tipo == "superioridad" else "Equivalencia"
            rows.append(
                [
                    label,
                    f"{name} ({kind.lower()})",
                    num(r.diferencia, 2, scale=100.0),
                    interval(r.ic95_inf, r.ic95_sup, 2),
                    p_value(r.p_ajustado),
                    DECISIONS[r.decision],
                ]
            )
    head = [
        "Índice",
        "Comparación",
        "$d$ (puntos)",
        "IC 95\\,\\%",
        "$p$ ajust.",
        "Decisión",
    ]
    return tabular(head, rows, "llrcrl")


PAIRS: Final = [
    ("regional", "internacional", "Regional -- internacional"),
    ("regional", "ad_hoc", "Regional -- ad hoc"),
    ("internacional", "ad_hoc", "Internacional -- ad hoc"),
]


def table_mcnemar(mcnemar: pd.DataFrame) -> str:
    """Conteos discordantes, estadístico z y valor p de McNemar por par."""
    rows = []
    for index, label in INDEX_NAMES.items():
        for a, b, name in PAIRS:
            r = _pick(mcnemar, indice=index, a=a, b_estrategia=b)
            rows.append(
                [
                    label,
                    name,
                    str(int(r.b)),
                    str(int(r.c)),
                    num(r.z, 2),
                    p_value(r.p_bilateral),
                ]
            )
    head = ["Índice", "Par", "$b$", "$c$", "$z$", "$p$"]
    return tabular(head, rows, "llrrrr")


def _diff(row: pd.Series) -> str:
    value = num(row["diferencia"], 1, scale=100.0)
    return f"{value}\\;{interval(row['ic95_inf'], row['ic95_sup'], 1)}"


def table_sensitivity(decisions: pd.DataFrame, descriptive: pd.DataFrame) -> str:
    """Diferencia regional menos otra estrategia según ancho de borde y método."""
    rows = []
    for index, label in INDEX_NAMES.items():
        for key, name in COMPARISONS.items():
            other = key.removeprefix("regional_vs_").replace("_", "")
            other = "ad_hoc" if other == "adhoc" else other
            width = descriptive[
                (descriptive["analisis"] == "ancho_borde")
                & (descriptive["indice"] == index)
                & (descriptive["a"] == "regional")
                & (descriptive["b_estrategia"] == other)
            ]
            kde = _pick(
                descriptive,
                analisis="metodo_kde",
                indice=index,
                a="regional",
                b_estrategia=other,
            )
            main = _pick(decisions, indice=index, comparacion=key)
            cells = {int(w.ancho_borde_px): _diff(w) for _, w in width.iterrows()}
            rows.append(
                [
                    label,
                    name,
                    cells[0],
                    f"{num(main.diferencia, 1, scale=100.0)}\\;"
                    f"{interval(main.ic95_inf, main.ic95_sup, 1)}",
                    cells[2],
                    f"{_diff(kde)} ({percent(kde.cobertura, 0)}\\,\\%)",
                ]
            )
    head = [
        "Índice",
        "Comparación",
        "Borde 0",
        "Borde 1 (principal)",
        "Borde 2",
        "KDE (cobertura)",
    ]
    return tabular(head, rows, "llcccc")


def table_strata(metrics: pd.DataFrame) -> str:
    """Exactitud global por uso de suelo y por AOI, para cada mapa."""
    main = principal_metrics(metrics)
    main = main[main["metrica"] == "exactitud_global"]
    cols = [
        ("todas", "forestal"),
        ("todas", "otras"),
        ("001", "todos"),
        ("003", "todos"),
        ("004", "todos"),
    ]
    rows = []
    for index, label in INDEX_NAMES.items():
        for strategy, name in STRATEGIES.items():
            sub = main[(main["indice"] == index) & (main["estrategia"] == strategy)]
            cells = [percent(_pick(sub, aoi=a, uso=u).valor) for a, u in cols]
            rows.append([label, name, *cells])
    head = ["Índice", "Estrategia", "Forestal", "Otras", "AOI 01", "AOI 03", "AOI 04"]
    return tabular(head, rows, "llrrrrr")


def table_severity(disagreement: pd.DataFrame) -> str:
    """Desacuerdo total, de cantidad y de asignación entre mapas de severidad."""
    main = disagreement[
        (disagreement["grupo"] == "principal")
        & (disagreement["aoi"] == "todas")
        & (disagreement["uso"] == "todos")
        & (disagreement["dominio"] == "todos")
    ]
    rows = []
    for index, label in INDEX_NAMES.items():
        for a, b, name in PAIRS:
            r = _pick(main, indice=index, estrategia_a=a, estrategia_b=b)
            rows.append(
                [
                    label,
                    name,
                    percent(r.desacuerdo_total),
                    percent(r.desacuerdo_cantidad),
                    percent(r.desacuerdo_asignacion),
                    percent(r.proporcion_adyacentes, 0),
                    num(r.diferencia_media_clase, 2),
                ]
            )
    head = [
        "Índice",
        "Par",
        "Total (\\%)",
        "Cantidad (\\%)",
        "Asignación (\\%)",
        "Una clase (\\%)",
        "Dif. de clase",
    ]
    return tabular(head, rows, "llrrrrr")


def table_stability(summary: pd.DataFrame) -> str:
    """Cambio relativo del umbral regional ante la semilla y los datos."""
    names = {"semilla": "Semilla (20)", "datos": "90\\,\\% de los píxeles (10)"}
    methods = {"kde_minimo": "KDE", "otsu_multinivel": "Otsu"}
    rows = []
    for test in ("semilla", "datos"):
        for method in ("kde_minimo", "otsu_multinivel"):
            sub = summary[(summary["prueba"] == test) & (summary["metodo"] == method)]
            for scope in ("principal", "otros"):
                part = sub[sub["ambito"] == scope]
                if part.empty:
                    continue
                r = part.iloc[0]
                rows.append(
                    [
                        names[test],
                        methods[method],
                        "Forestal y otras" if scope == "principal" else "Urbano",
                        str(int(r.cortes)),
                        percent(r.mediana),
                        percent(r.maximo),
                        str(int(r.sensibles)),
                    ]
                )
    head = [
        "Prueba",
        "Método",
        "Estratos",
        "Cortes",
        "Mediana (\\%)",
        "Máximo (\\%)",
        "$>10\\,\\%$",
    ]
    return tabular(head, rows, "lllrrrr")


def table_cv_comparison(
    regional: pd.DataFrame, published: Mapping[str, Sequence[float]]
) -> str:
    """CV entre incendios de cada corte: publicado (Parks et al., 2014) y propio.

    Args:
        regional: ``umbral_regional_por_corte`` (se usan las filas de Otsu).
        published: índice -> CV publicado de los cortes 1, 2 y 3.
    """
    own = regional[regional["metodo"] == "otsu_multinivel"]
    rows = []
    for index, label in INDEX_NAMES.items():
        rows.append(
            [label, "Parks et al. (18 incendios)"]
            + [num(v, 2) for v in published[index]]
        )
        for stratum in ("forestal", "otras"):
            cells = [
                num(_pick(own, indice=index, estrato=stratum, corte_k=k).cv, 2)
                for k in (1, 2, 3)
            ]
            rows.append([label, f"Este trabajo, {stratum}", *cells])
    head = ["Índice", "Fuente", "Corte 1", "Corte 2", "Corte 3"]
    return tabular(head, rows, "llrrr")


def build_macros(tables: Mapping[str, pd.DataFrame]) -> dict[str, str]:
    """Cifras citadas en la prosa, con nombres de macro solo con letras.

    Args:
        tables: ``metricas``, ``decisiones``, ``mcnemar``, ``descriptiva``,
            ``desacuerdo``, ``estabilidad``, ``reparto``.

    Raises:
        ValueError: si algún nombre de macro contiene caracteres no permitidos.
    """
    out: dict[str, str] = {}
    main = principal_metrics(tables["metricas"])
    main = main[(main["aoi"] == "todas") & (main["uso"] == "todos")]
    for index in INDEX_NAMES:
        key = "Dnbr" if index == "dnbr" else "Rdnbr"
        for strategy, name in STRATEGIES.items():
            sub = main[(main["indice"] == index) & (main["estrategia"] == strategy)]
            tag = f"{name.replace(' ', '')}{key}"
            out[f"Global{tag}"] = percent(_pick(sub, metrica="exactitud_global").valor)
            out[f"Usuario{tag}"] = percent(
                _pick(sub, metrica="exactitud_usuario", clase="quemado").valor
            )
            out[f"Productor{tag}"] = percent(
                _pick(sub, metrica="exactitud_productor", clase="quemado").valor
            )
            out[f"Kappa{tag}"] = num(_pick(sub, metrica="kappa").valor, 2)
    for index in INDEX_NAMES:
        key = "Dnbr" if index == "dnbr" else "Rdnbr"
        for comp, short in (
            ("regional_vs_internacional", "Int"),
            ("regional_vs_ad_hoc", "Adh"),
        ):
            r = _pick(tables["decisiones"], indice=index, comparacion=comp)
            tag = f"{key}{short}"
            out[f"Dif{tag}"] = num(r.diferencia, 2, scale=100.0)
            out[f"IcInf{tag}"] = num(r.ic95_inf, 2, scale=100.0)
            out[f"IcSup{tag}"] = num(r.ic95_sup, 2, scale=100.0)
            out[f"PAjustado{tag}"] = p_value(r.p_ajustado)
        for a, b, short in (
            ("regional", "internacional", "RegInt"),
            ("regional", "ad_hoc", "RegAdh"),
            ("internacional", "ad_hoc", "IntAdh"),
        ):
            r = _pick(tables["mcnemar"], indice=index, a=a, b_estrategia=b)
            out[f"McnemarZ{key}{short}"] = num(r.z, 2)
            out[f"McnemarB{key}{short}"] = str(int(r.b))
            out[f"McnemarC{key}{short}"] = str(int(r.c))
        dis = tables["desacuerdo"]
        dis = dis[
            (dis["grupo"] == "principal")
            & (dis["aoi"] == "todas")
            & (dis["uso"] == "todos")
            & (dis["dominio"] == "todos")
        ]
        for a, b, short in (
            ("regional", "internacional", "RegInt"),
            ("regional", "ad_hoc", "RegAdh"),
            ("internacional", "ad_hoc", "IntAdh"),
        ):
            r = _pick(dis, indice=index, estrategia_a=a, estrategia_b=b)
            out[f"DesacTotal{key}{short}"] = percent(r.desacuerdo_total)
            out[f"DesacCant{key}{short}"] = percent(r.desacuerdo_cantidad)
            out[f"DesacAsig{key}{short}"] = percent(r.desacuerdo_asignacion)
    alloc = tables["reparto"]
    out["PuntosInterior"] = str(int(alloc["n"].sum()))
    out["PuntosBorde"] = str(int(alloc["n_borde"].sum()))
    out["PuntosTotal"] = str(int(alloc["n"].sum() + alloc["n_borde"].sum()))
    stab = tables["estabilidad"]
    for test, tag in (("semilla", "Semilla"), ("datos", "Datos")):
        for method, mtag in (("kde_minimo", "Kde"), ("otsu_multinivel", "Otsu")):
            sub = stab[
                (stab["prueba"] == test)
                & (stab["metodo"] == method)
                & (stab["ambito"] == "principal")
            ]
            if len(sub):
                out[f"Sensibles{tag}{mtag}"] = str(int(sub.iloc[0].sensibles))
                out[f"CortesEstab{tag}{mtag}"] = str(int(sub.iloc[0].cortes))
                out[f"CambioMediano{tag}{mtag}"] = percent(sub.iloc[0].mediana)
                out[f"CambioMaximo{tag}{mtag}"] = percent(sub.iloc[0].maximo)
    if "regional" in tables:
        out.update(stability_macros(tables["regional"]))
    validate_macro_names(out)
    return out


def stability_counts(regional: pd.DataFrame) -> dict[str, int]:
    """Cortes de dNBR y RdNBR con Otsu (forestal y otras) que cumplen cada criterio.

    Sirve para mostrar cuánto depende la etiqueta «estable» del criterio: el CV con
    distintos límites y la dispersión relativa robusta IQR / |mediana|.
    """
    part = regional[
        (regional["metodo"] == "otsu_multinivel")
        & regional["indice"].isin(INDEX_NAMES)
        & regional["estrato"].isin(["forestal", "otras"])
    ]
    cv = part["cv"].to_numpy(dtype=float)
    iqr = part["iqr_rel"].to_numpy(dtype=float)
    return {
        "cortes": int(len(part)),
        "cv_020": int((cv <= 0.20).sum()),
        "cv_025": int((cv <= 0.25).sum()),
        "cv_030": int((cv <= 0.30).sum()),
        "iqr_020": int((iqr <= 0.20).sum()),
    }


def stability_macros(regional: pd.DataFrame) -> dict[str, str]:
    """Macros con los conteos de ``stability_counts``."""
    n = stability_counts(regional)
    return {
        "CortesOtsuPrincipal": str(n["cortes"]),
        "EstablesCvVeinte": str(n["cv_020"]),
        "EstablesCvVeinticinco": str(n["cv_025"]),
        "EstablesCvTreinta": str(n["cv_030"]),
        "EstablesIqrVeinte": str(n["iqr_020"]),
        "InestablesCvVeinte": str(n["cortes"] - n["cv_020"]),
    }


def validate_macro_names(macros: Mapping[str, str]) -> None:
    """LaTeX solo admite letras en el nombre de una macro.

    Raises:
        ValueError: si algún nombre tiene otros caracteres.
    """
    bad = [name for name in macros if not MACRO_NAME.match(name)]
    if bad:
        raise ValueError(f"Nombres de macro no válidos: {bad}")


def macro_file(macros: Mapping[str, str]) -> str:
    """Archivo LaTeX con ``\\providecommand{\\cifraNombre}{valor}`` por cifra."""
    lines = [
        f"\\providecommand{{\\cifra{k}}}{{{v}}}" for k, v in sorted(macros.items())
    ]
    return (
        "% Generado por el flujo (regla build_report_tables). No editar a mano.\n"
        + "\n".join(lines)
        + "\n"
    )
