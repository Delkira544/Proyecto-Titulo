"""Tablas LaTeX del informe final y de sus anexos, desde las salidas del flujo.

Funciones puras: reciben tablas como ``DataFrame`` y devuelven fragmentos LaTeX.
Las tablas largas se entregan como entornos ``longtable`` completos (con su
``caption`` y ``label``); las demás como ``tabular``.
"""

from collections.abc import Sequence
from typing import Final, cast

import pandas as pd

from burnsev.report import INDEX_NAMES, num, percent, tabular

ALL_INDICES: Final = {"dnbr": "dNBR", "rdnbr": "RdNBR", "bai": "BAI", "mirbi": "MIRBI"}
STRATUM_NAMES: Final = {"forestal": "Forestal", "otras": "Otras", "urbano": "Urbano"}
METHOD_NAMES: Final = {
    "otsu_multinivel": "Otsu",
    "kde_minimo": "KDE",
    "cortes_publicados": "Publicado",
}
STRATEGY_NAMES: Final = {
    "internacional": "Internacional",
    "regional": "Regional",
    "adhoc": "Ad hoc",
}
_ESCAPES: Final = {
    "\\": "\\textbackslash{}",
    "&": "\\&",
    "%": "\\%",
    "$": "\\$",
    "#": "\\#",
    "_": "\\_",
    "{": "\\{",
    "}": "\\}",
    "~": "\\textasciitilde{}",
    "^": "\\textasciicircum{}",
}


def escape(text: object) -> str:
    """Escapa los caracteres especiales de LaTeX en un texto de datos."""
    return "".join(_ESCAPES.get(ch, ch) for ch in str(text))


# Grafías con tildes perdidas en la codificación de los perímetros CONAF. Solo se
# corrigen al presentar las tablas; los datos de origen no se modifican.
COMMUNE_SPELLING: Final = {
    "Alto Biob__o": "Alto Biobío",
    "Alto Biobio": "Alto Biobío",
    "Los Angeles": "Los Ángeles",
    "Mulchen": "Mulchén",
    "Santa Barbara": "Santa Bárbara",
    "Tom__": "Tomé",
}


def commune_name(raw: object) -> str:
    """Nombre de comuna con la grafía unificada para las tablas del informe."""
    return COMMUNE_SPELLING.get(str(raw), str(raw))


def thousands(value: float) -> str:
    """Entero con separador de miles fino."""
    return f"{int(round(float(value))):,}".replace(",", "\\,")


def longtable(
    header: Sequence[str],
    rows: Sequence[Sequence[str]],
    align: str,
    *,
    caption: str,
    label: str,
) -> str:
    """Entorno ``longtable`` con encabezado repetido, ``caption`` y ``label``.

    Raises:
        ValueError: si una fila no tiene tantas celdas como el encabezado.
    """
    if len(align) != len(header):
        raise ValueError("La alineación debe tener una letra por columna")
    for row in rows:
        if len(row) != len(header):
            raise ValueError(f"Fila con {len(row)} celdas y {len(header)} columnas")
    head = " & ".join(header) + " \\\\"
    body = "\n".join(" & ".join(row) + " \\\\" for row in rows)
    return (
        f"\\begin{{longtable}}{{{align}}}\n"
        f"\\caption{{{caption}}}\\label{{{label}}}\\\\\n"
        f"\\toprule\n{head}\n\\midrule\n\\endfirsthead\n"
        f"\\toprule\n{head}\n\\midrule\n\\endhead\n"
        "\\bottomrule\n\\endfoot\n"
        f"{body}\n\\end{{longtable}}\n"
    )


def table_fires(summary: pd.DataFrame) -> str:
    """Incendios de calibración utilizables (anexo)."""
    rows = [
        [
            escape(r["fire_id"]),
            escape(commune_name(r["comuna"])),
            str(r["fecha_inicio"]),
            str(r["fecha_pre"]),
            str(r["fecha_post"]),
            num(r["superficie_ha"], 1),
            num(r["nubosidad_pre_pct"], 1),
            num(r["nubosidad_post_pct"], 1),
        ]
        for r in summary.sort_values("fire_id").to_dict("records")
    ]
    head = [
        "ID",
        "Comuna",
        "Inicio",
        "Escena pre",
        "Escena post",
        "ha",
        "Nub. pre",
        "Nub. post",
    ]
    return longtable(
        head,
        rows,
        "llllllrr"[:5] + "rrr",
        caption="Incendios de calibración utilizables: fechas de inicio y de las "
        "escenas, superficie y nubosidad medida dentro del perímetro (\\%).",
        label="anx:tab:incendios",
    )


def table_index_statistics(stats: pd.DataFrame) -> str:
    """Mediana y cuartiles de cada índice dentro y fuera de los perímetros."""
    records = stats.to_dict("records")
    found = {(r["estrato"], r["zona"], r["indice"]): r for r in records}
    rows = []
    for stratum in ("forestal", "otras", "urbano"):
        for index, label in ALL_INDICES.items():
            digits = 0 if index == "bai" else 3
            cells = []
            for zone in ("dentro", "fuera"):
                r = found[(stratum, zone, index)]
                cells.append(
                    f"{num(r['mediana'], digits)} "
                    f"[{num(r['q1'], digits)};\\,{num(r['q3'], digits)}]"
                )
            rows.append(
                [
                    STRATUM_NAMES[stratum],
                    label,
                    thousands(found[(stratum, "dentro", index)]["n"]),
                    *cells,
                ]
            )
    head = [
        "Estrato",
        "Índice",
        "Píxeles dentro",
        "Dentro: mediana [Q1; Q3]",
        "Entorno: mediana [Q1; Q3]",
    ]
    return tabular(head, rows, "llrcc")


def table_multimodality(pool: pd.DataFrame) -> str:
    """Pruebas de multimodalidad por combinación agregada de índice y estrato."""
    rows = []
    for r in pool.to_dict("records"):
        rows.append(
            [
                STRATUM_NAMES[r["estrato"]],
                ALL_INDICES[r["indice"]],
                num(r["p_silverman"], 3),
                num(r["p_dip"], 3),
                str(int(r["k_bic"])),
                "Multimodal" if r["decision_final"] == "multimodal" else "Unimodal",
            ]
        )
    head = [
        "Estrato",
        "Índice",
        "$p$ Silverman",
        "$p$ \\textit{dip}",
        "Modas (BIC)",
        "Decisión",
    ]
    return tabular(head, rows, "llrrrl")


def table_sufficiency(table: pd.DataFrame) -> str:
    """Suficiencia de píxeles e incendios por estrato."""
    rows = [
        [
            STRATUM_NAMES[r["estrato"]],
            thousands(r["pixeles"]),
            str(int(r["incendios_aportantes"])),
            num(r["mayor_aporte_pct"], 1),
            "Suficiente" if r["suficiente"] else "Insuficiente",
        ]
        for r in table.to_dict("records")
    ]
    head = [
        "Estrato",
        "Píxeles analizables",
        "Incendios",
        "Mayor aporte de un incendio (\\%)",
        "Estado",
    ]
    return tabular(head, rows, "lrrrl")


def table_validation_scenes(catalog: pd.DataFrame, scenes: pd.DataFrame) -> str:
    """Áreas de interés del evento: fechas, escenas, nubosidad y superficie."""
    rows = []
    for r in catalog.sort_values("fire_id").to_dict("records"):
        own = scenes[scenes["fire_id"] == r["fire_id"]]
        pre = sorted(set(own[own["lado"] == "pre"]["fecha"]))
        post = sorted(set(own[own["lado"] == "post"]["fecha"]))
        rows.append(
            [
                escape(str(r["nombre"]).replace("EMSR859 ", "")),
                thousands(r["superficie_ha_calc"]),
                str(r["fecha_termino"]),
                ", ".join(map(str, pre)),
                ", ".join(map(str, post)),
                num(r["nubosidad_pre_pct"], 1),
                num(r["nubosidad_post_pct"], 1),
            ]
        )
    head = [
        "AOI",
        "Zona (ha)",
        "Imagen ref.",
        "Escena pre",
        "Escena post",
        "Nub. pre",
        "Nub. post",
    ]
    return tabular(head, rows, "lrlllrr")


def table_reference_layers(layers: pd.DataFrame) -> str:
    """Capa de área quemada de EMSR859 por área de interés."""
    # AOI02 queda fuera del Biobío y no se usa (ADR-0020)
    own = pd.DataFrame(
        layers[(layers["capa"] == "observedEventA") & (layers["aoi"] != "02")]
    )
    rows = [
        [
            f"AOI{int(r['aoi']):02d}",
            str(int(r["n"])),
            thousands(r["area_ha"]),
            num(r["pct_bajo_umm"], 1),
        ]
        for r in own.to_dict("records")
    ]
    head = ["AOI", "Polígonos", "Área quemada (ha)", "Polígonos bajo la UMM (\\%)"]
    return tabular(head, rows, "lrrr")


def table_regional_all(regional: pd.DataFrame) -> str:
    """Todos los cortes regionales de forestal y otras (anexo)."""
    part = pd.DataFrame(
        regional[regional["estrato"].isin(["forestal", "otras"])]
    ).sort_values(["indice", "estrato", "metodo", "corte_k"])
    rows = []
    for r in part.to_dict("records"):
        digits = 1 if r["indice"] == "bai" else 3
        rows.append(
            [
                ALL_INDICES[r["indice"]],
                STRATUM_NAMES[r["estrato"]],
                METHOD_NAMES[r["metodo"]],
                str(int(r["corte_k"])),
                str(int(r["n_incendios"])),
                num(r["mediana"], digits),
                num(r["q1"], digits),
                num(r["q3"], digits),
                num(r["cv"], 2),
                escape(str(r["estado_corte"]).capitalize()),
            ]
        )
    head = [
        "Índice",
        "Estrato",
        "Método",
        "Corte",
        "$n$",
        "Mediana",
        "Q1",
        "Q3",
        "CV",
        "Estado",
    ]
    return longtable(
        head,
        rows,
        "lllrrrrrrl",
        caption="Umbrales regionales de todos los índices en forestal y otras "
        "coberturas, con Otsu y KDE ($n$: incendios con umbral).",
        label="anx:tab:regional",
    )


def table_adhoc(adhoc: pd.DataFrame) -> str:
    """Cortes ad hoc de dNBR y RdNBR por área de interés (anexo)."""
    part = pd.DataFrame(
        adhoc[
            adhoc["indice"].isin(INDEX_NAMES)
            & adhoc["estrato"].isin(["forestal", "otras"])
        ]
    )
    keys = ["indice", "estrato", "metodo", "fire_id"]
    rows = []
    for key, group in part.groupby(keys):
        index, stratum, method, fire = cast(tuple, key)
        cuts = group.sort_values("corte_k")
        values = [
            num(v, 3) if s == "ok" else "--"
            for v, s in zip(cuts["umbral"], cuts["estado"], strict=True)
        ]
        rows.append(
            [
                INDEX_NAMES[index],
                STRATUM_NAMES[stratum],
                METHOD_NAMES[method],
                f"AOI{str(fire)[-3:]}",
                *values,
            ]
        )
    head = ["Índice", "Estrato", "Método", "AOI", "Corte 1", "Corte 2", "Corte 3"]
    return longtable(
        head,
        rows,
        "llllrrr",
        caption="Cortes ad hoc calculados sobre el propio evento (``--'': el KDE "
        "no alcanzó los tres mínimos).",
        label="anx:tab:adhoc",
    )


def table_unburned_contrast(contrast: pd.DataFrame) -> str:
    """Corte 1 frente al límite superior de lo no quemado en la calibración."""
    labels = {
        "otsu_multinivel_por_incendio": "Otsu por incendio",
        "otsu_multinivel_regional": "Otsu regional",
        "internacional": "Internacional",
    }
    part = pd.DataFrame(
        contrast[
            contrast["indice"].isin(INDEX_NAMES)
            & contrast["estrato"].isin(["forestal", "otras"])
            & contrast["origen_corte"].isin(labels)
        ]
    )
    rows = []
    for r in part.sort_values(["indice", "estrato", "origen_corte"]).to_dict("records"):
        rows.append(
            [
                INDEX_NAMES[r["indice"]],
                STRATUM_NAMES[r["estrato"]],
                labels[r["origen_corte"]],
                num(r["limite_mediano"], 3),
                num(r["corte1_mediano"], 3),
                percent(r["proporcion_corte_sobre_limite"], 0),
            ]
        )
    head = [
        "Índice",
        "Estrato",
        "Origen del corte",
        "Límite no quemado",
        "Corte 1",
        "Incendios con corte sobre el límite (\\%)",
    ]
    return tabular(head, rows, "lllrrr")


def table_accuracy_by_aoi(metrics: pd.DataFrame) -> str:
    """Exactitudes por área de interés de los mapas principales (anexo)."""
    main = pd.DataFrame(
        metrics[
            (metrics["grupo"] == "principal")
            & (metrics["analisis"] == "principal")
            & (metrics["uso"] == "todos")
            & (metrics["aoi"] != "todas")
        ]
    )
    wanted = {
        ("exactitud_global", "ambas"): 0,
        ("exactitud_usuario", "quemado"): 1,
        ("exactitud_productor", "quemado"): 2,
    }
    cells: dict[tuple, list[str]] = {}
    for r in main.to_dict("records"):
        slot = wanted.get((r["metrica"], r["clase"]))
        if slot is None:
            continue
        key = (r["indice"], r["aoi"], r["estrategia"])
        cells.setdefault(key, ["--"] * 3)[slot] = (
            f"{percent(r['valor'])} [{percent(r['ic_inf'])};\\,{percent(r['ic_sup'])}]"
        )
    order = list(STRATEGY_NAMES)
    rows = [
        [INDEX_NAMES[i], f"AOI{a}", STRATEGY_NAMES[s], *cells[(i, a, s)]]
        for i, a, s in sorted(cells, key=lambda k: (k[0], k[1], order.index(k[2])))
    ]
    head = [
        "Índice",
        "AOI",
        "Estrategia",
        "Global (\\%)",
        "Usuario (\\%)",
        "Productor (\\%)",
    ]
    return longtable(
        head,
        rows,
        "lllccc",
        caption="Exactitud por área de interés (borde de un píxel excluido), con "
        "intervalos del 95\\,\\%; usuario y productor de la clase quemado.",
        label="anx:tab:exactitud-aoi",
    )


def table_accuracy_secondary(metrics: pd.DataFrame) -> str:
    """Exactitud global de los mapas de sensibilidad y descriptivos (anexo)."""
    part = pd.DataFrame(
        metrics[
            (metrics["grupo"] != "principal")
            & (metrics["analisis"] == "principal")
            & (metrics["aoi"] == "todas")
            & (metrics["uso"] == "todos")
        ]
    )
    glob = pd.DataFrame(part[part["metrica"] == "exactitud_global"])
    cover = pd.DataFrame(part[part["metrica"] == "cobertura_mapa"])
    cov = {
        (r["indice"], r["estrategia"], r["metodo"]): r["valor"]
        for r in cover.to_dict("records")
    }
    rows = [
        [
            ALL_INDICES[r["indice"]],
            STRATEGY_NAMES[r["estrategia"]],
            METHOD_NAMES[r["metodo"]],
            percent(r["valor"]),
            f"[{percent(r['ic_inf'])};\\,{percent(r['ic_sup'])}]",
            percent(cov[(r["indice"], r["estrategia"], r["metodo"])], 0),
        ]
        for r in glob.sort_values(["indice", "estrategia", "metodo"]).to_dict("records")
    ]
    head = [
        "Índice",
        "Estrategia",
        "Método",
        "Global (\\%)",
        "IC 95\\,\\%",
        "Cobertura (\\%)",
    ]
    return tabular(head, rows, "lllrcr")


def table_class_areas(areas: pd.DataFrame) -> str:
    """Porcentaje del área con clase asignado a cada nivel, por estrategia."""
    part = pd.DataFrame(
        areas[
            (areas["aoi"] == "todas")
            & (areas["uso"] == "todos")
            & areas["indice"].isin(INDEX_NAMES)
            & areas["metodo"].isin(["otsu_multinivel", "cortes_publicados"])
        ]
    )
    rows = []
    for index, label in INDEX_NAMES.items():
        for strategy, name in STRATEGY_NAMES.items():
            own = part[(part["indice"] == index) & (part["estrategia"] == strategy)]
            hectares = dict(zip(own["clase"], own["hectareas"], strict=True))
            total = sum(hectares.get(k, 0.0) for k in (1, 2, 3, 4))
            if total <= 0:
                continue
            rows.append(
                [label, name]
                + [percent(hectares.get(k, 0.0) / total) for k in (1, 2, 3, 4)]
                + [thousands(total)]
            )
    head = [
        "Índice",
        "Estrategia",
        "Sin quemar",
        "Baja",
        "Moderada",
        "Alta",
        "Total (ha)",
    ]
    return tabular(head, rows, "llrrrrr")


def table_disagreement_by_use(disagreement: pd.DataFrame) -> str:
    """Desacuerdo entre mapas por uso de suelo (principales)."""
    part = pd.DataFrame(
        disagreement[
            (disagreement["grupo"] == "principal")
            & (disagreement["aoi"] == "todas")
            & (disagreement["uso"] != "todos")
            & (disagreement["dominio"] == "todos")
        ]
    )
    names = {
        ("regional", "internacional"): "Regional -- internacional",
        ("regional", "ad_hoc"): "Regional -- ad hoc",
        ("internacional", "ad_hoc"): "Internacional -- ad hoc",
    }
    rows = []
    for index, label in INDEX_NAMES.items():
        for use in ("forestal", "otras"):
            for (a, b), name in names.items():
                own = pd.DataFrame(
                    part[
                        (part["indice"] == index)
                        & (part["uso"] == use)
                        & (part["estrategia_a"] == a)
                        & (part["estrategia_b"] == b)
                    ]
                )
                if len(own) != 1:
                    raise ValueError(f"Falta {index} {use} {a} {b}")
                r = own.to_dict("records")[0]
                rows.append(
                    [
                        label,
                        STRATUM_NAMES[use],
                        name,
                        percent(r["desacuerdo_total"]),
                        percent(r["desacuerdo_cantidad"]),
                        percent(r["desacuerdo_asignacion"]),
                    ]
                )
    head = ["Índice", "Uso", "Par", "Total (\\%)", "Cantidad (\\%)", "Asignación (\\%)"]
    return tabular(head, rows, "lllrrr")
