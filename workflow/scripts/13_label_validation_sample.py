"""Etiqueta los puntos de la muestra con EMSR859 y lee la clase de cada mapa."""

from pathlib import Path
from typing import cast

import geopandas as gpd
import pandas as pd
import rasterio

from burnsev.accuracy import label_reference
from burnsev.exports import check_alignment
from burnsev.runlog import setup_logging

params = snakemake.params
logger = setup_logging(snakemake.log[0], dict(params))
points = pd.read_csv(snakemake.input.points, dtype={"aoi": str, "punto_id": str})
reference = gpd.read_file(snakemake.input.reference)
if reference.crs is None or not reference.geometry.is_valid.all():
    raise ValueError("Referencia sin CRS o con geometrías inválidas")
reference = reference.to_crs(params.crs)
widths = sorted({params.width_px, *[w for w in params.extra_widths if w > 0]})

frames = []
for severity_path, labels_path in zip(
    snakemake.input.severity, snakemake.input.labels, strict=True
):
    fire_id = next(
        part for part in severity_path.split("_") if part.startswith("emsr2026-")
    )
    with rasterio.open(severity_path) as sev, rasterio.open(labels_path) as lab:
        check_alignment(
            {
                "crs": str(sev.crs),
                "transform": tuple(sev.transform)[:6],
                "shape": sev.shape,
            },
            {
                "crs": str(lab.crs),
                "transform": tuple(lab.transform)[:6],
                "shape": lab.shape,
            },
        )
        bands = dict(zip(sev.descriptions, sev.read(), strict=True))
        zone = dict(zip(lab.descriptions, lab.read(), strict=True))["zona"] == 1
        transform, shape = sev.transform, sev.shape
    subset = cast(pd.DataFrame, points.loc[points["fire_id"] == fire_id].copy())
    if subset.empty:
        raise ValueError(f"{fire_id}: sin puntos en la muestra")
    rows, cols = subset["fila"].to_numpy(), subset["columna"].to_numpy()
    geometry = reference.loc[reference["fire_id"] == fire_id].geometry.union_all()
    labelled = label_reference(
        geometry,
        transform,
        shape,
        rows,
        cols,
        zone,
        sub=params.sub,
        majority=params.majority,
        widths=widths,
    )
    # control: el borde principal debe coincidir con el dominio del sorteo
    expected = (subset["dominio"] == "borde").to_numpy()
    if (labelled[f"borde_{params.width_px}"] != expected).any():
        raise ValueError(f"{fire_id}: el borde no coincide con el dominio sorteado")
    extra = pd.DataFrame(
        {
            "referencia": labelled["referencia"],
            **{f"borde_{w}": labelled[f"borde_{w}"].astype(int) for w in widths},
            **{f"mapa__{name}": band[rows, cols] for name, band in bands.items()},
        },
        index=subset.index,
    )
    frames.append(pd.concat([subset, extra], axis=1))

result = pd.concat(frames).sort_values("punto_id")
if len(result) != len(points):
    raise ValueError("Quedaron puntos sin etiquetar")
Path(snakemake.output[0]).parent.mkdir(parents=True, exist_ok=True)
result.to_csv(snakemake.output[0], index=False)
logger.info("Etiquetados %d puntos", len(result))
