"""Diseño y sorteo de la muestra de validación (ADR-0028).

El diseño se determina **sin comparar ningún mapa con la referencia**: de la
geometría de referencia solo se derivan los dominios interior y borde; el tamaño
usa las proporciones y discrepancias de los mapas, y el sorteo usa los dominios.
Ninguna función de este módulo calcula exactitudes.

Estimadores: Stehman (2014, ec. 3 y 25). Aplicarlos a la diferencia pareada y
despejar el tamaño es aplicación propia (ADR-0028; fórmula por verificar).
"""

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike, NDArray
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy.ndimage import maximum_filter
from scipy.stats import norm
from shapely.geometry.base import BaseGeometry

from burnsev.multimodality import seed_for

INTERIOR, EDGE = 1, 2
DOMAIN_NAMES = {INTERIOR: "interior", EDGE: "borde"}
_BLOCK_ROWS = 256  # filas por bloque al rasterizar (solo memoria)


def coverage_fraction(
    geometry: BaseGeometry, transform: Affine, shape: tuple[int, int], sub: int
) -> NDArray[np.float32]:
    """Fracción de cada píxel cubierta por ``geometry``.

    Se estima con los centros de ``sub`` x ``sub`` subpíxeles. La geometría debe
    estar en el CRS de la grilla. Procesa por bloques de filas.
    """
    if sub < 1:
        raise ValueError("sub debe ser >= 1")
    height, width = shape
    out = np.zeros(shape, dtype=np.float32)
    parts = [g for g in getattr(geometry, "geoms", [geometry]) if not g.is_empty]
    if not parts:
        return out
    shapes = [(g, 1) for g in parts]
    for start in range(0, height, _BLOCK_ROWS):
        rows = min(_BLOCK_ROWS, height - start)
        raster = rasterize(
            shapes,
            out_shape=(rows * sub, width * sub),
            transform=transform @ Affine.translation(0, start) @ Affine.scale(1 / sub),
            fill=0,
            dtype="uint8",
        )
        blocks = np.asarray(raster).reshape(rows, sub, width, sub)
        out[start : start + rows] = blocks.mean(axis=(1, 3))
    return out


def reference_border(
    burned: NDArray[np.bool_], zone: NDArray[np.bool_], width_px: int
) -> NDArray[np.bool_]:
    """Píxeles de la zona cuya ventana contiene las dos clases de referencia.

    La ventana tiene (2*width_px + 1) píxeles de lado. Lo que está fuera de la
    zona no cuenta: el límite de la zona no es un borde de clase.
    """
    if width_px < 0:
        raise ValueError("width_px debe ser >= 0")
    if width_px == 0:
        return np.zeros(zone.shape, dtype=bool)
    size = 2 * width_px + 1
    has_burned = maximum_filter(
        (burned & zone).astype(np.uint8), size=size, mode="constant"
    )
    has_unburned = maximum_filter(
        (~burned & zone).astype(np.uint8), size=size, mode="constant"
    )
    return (has_burned == 1) & (has_unburned == 1) & zone


def sampling_domain(frame: NDArray[np.bool_], border: NDArray[np.bool_]) -> NDArray:
    """Dominio por píxel: 0 fuera del marco, 1 interior, 2 borde."""
    domain = np.where(border, EDGE, INTERIOR)
    return np.where(frame, domain, 0).astype(np.uint8)


def common_frame(
    maps: Mapping[str, NDArray],
    zone: NDArray[np.bool_],
    strata: NDArray,
    strata_codes: Sequence[int],
) -> NDArray[np.bool_]:
    """Marco común: zona, con estrato y con clase (> 0) en todos los mapas."""
    if not maps:
        raise ValueError("No hay mapas para definir el marco")
    has_class = np.all(np.stack([m > 0 for m in maps.values()]), axis=0)
    return zone & np.isin(strata, list(strata_codes)) & has_class


def allocate_with_minimum(
    sizes: ArrayLike, total: int, minimum: int
) -> NDArray[np.int64]:
    """Reparto proporcional con un mínimo por estrato (restos mayores).

    Ningún estrato recibe más que su tamaño; en ese caso la suma queda bajo
    ``total``.

    Raises:
        ValueError: si ``total`` no alcanza para el mínimo de todos.
    """
    pop = np.asarray(sizes, dtype=float)
    if pop.size == 0 or (pop <= 0).any():
        raise ValueError("Los tamaños de estrato deben ser positivos")
    if total < minimum * pop.size:
        raise ValueError(f"total={total} no alcanza para el mínimo {minimum}")
    fixed = np.zeros(pop.size, dtype=bool)
    while True:
        if fixed.all():
            share = np.full(pop.size, float(minimum))
            break
        rest = total - minimum * fixed.sum()
        share = np.where(fixed, minimum, rest * pop / pop[~fixed].sum())
        new = ~fixed & (share < minimum)
        if not new.any():
            break
        fixed |= new
    whole = np.floor(share).astype(np.int64)
    order = np.argsort(-(share - whole))
    whole[order[: max(0, total - int(whole.sum()))]] += 1
    return np.minimum(whole, pop.astype(np.int64))


def class_minimum_met(
    n: NDArray, burned_share: NDArray, minimum: float, n_sd: float
) -> bool:
    """C1: en cada mapa y clase, esperados - ``n_sd`` desviaciones >= ``minimum``.

    Args:
        n: puntos por estrato.
        burned_share: (mapas, estratos), proporción mapeada como quemada.
    """
    for row in np.atleast_2d(burned_share):
        for p in (row, 1.0 - row):
            expected = float((n * p).sum())
            sd = float(np.sqrt((n * p * (1.0 - p)).sum()))
            if expected - n_sd * sd < minimum:
                return False
    return True


def group_minimum(
    sizes: NDArray,
    burned_share: NDArray,
    *,
    minimum_class: float,
    n_sd: float,
    minimum_stratum: int,
) -> int:
    """Menor total de una AOI (reparto por estrato) que cumple C1.

    Raises:
        ValueError: si C1 no se cumple ni muestreando todos los píxeles.
    """
    total = minimum_stratum * len(sizes)
    limit = int(np.sum(sizes))
    while total <= limit:
        n = allocate_with_minimum(sizes, total, minimum_stratum)
        if class_minimum_met(n, burned_share, minimum_class, n_sd):
            return total
        total += 1
    raise ValueError("C1 no se puede cumplir con los píxeles disponibles")


def standard_error_target(
    delta: float, alpha_side: float, power: float, assumed_diff: float = 0.0
) -> float:
    """Error estándar máximo de la diferencia para equivalencia.

    Aproximación normal. Con ``assumed_diff`` = 0 el error de tipo II se reparte
    entre los dos lados (z de 1 - (1 - potencia)/2); si es distinto de 0, domina
    un lado y se usa z de la potencia (ADR-0028).
    """
    if not 0 <= assumed_diff < delta:
        raise ValueError("Se requiere 0 <= diferencia supuesta < delta")
    if assumed_diff == 0:
        z_power = norm.ppf(1 - (1 - power) / 2)
    else:
        z_power = norm.ppf(power)
    return float((delta - assumed_diff) / (norm.ppf(1 - alpha_side) + z_power))


def paired_standard_error(
    weights: NDArray, disagreement: NDArray, n: NDArray, assumed_diff: float = 0.0
) -> float:
    """EE de la diferencia pareada: raíz de sum W_h^2 (psi_h - d^2) / n_h."""
    variance = np.maximum(disagreement - assumed_diff**2, 0.0)
    return float(np.sqrt((weights**2 * variance / n).sum()))


def plan_interior_allocation(
    strata: pd.DataFrame,
    *,
    map_columns: Sequence[str],
    pair_columns: Sequence[str],
    minimum_class: float,
    n_sd: float,
    minimum_stratum: int,
    delta: float,
    alpha_side: float,
    power: float,
    assumed_diff: float,
) -> tuple[pd.DataFrame, dict]:
    """Reparto interior del ADR-0028.

    1. Mínimo por AOI para C1.
    2. Reparto base: menor total que, con n_AOI = max(parte proporcional,
       mínimo), cumple la precisión con diferencia supuesta 0.
    3. Se multiplica por un factor común (>= 1) para la precisión con la
       diferencia supuesta, redondeando hacia arriba.

    Args:
        strata: una fila por estrato con ``aoi``, ``uso``, ``N`` (píxeles
            interiores), una columna por mapa (proporción quemada) y una por
            comparación (proporción en que discrepan los dos mapas).

    Returns:
        (tabla con la columna ``n``, resumen con mínimos, base y factor).

    Raises:
        ValueError: si no es factible.
    """
    table = strata.sort_values(["aoi", "uso"]).reset_index(drop=True)
    groups = {a: g for a, g in table.groupby("aoi", sort=True)}
    minima = {
        aoi: group_minimum(
            g["N"].to_numpy(float),
            g[list(map_columns)].to_numpy(float).T,
            minimum_class=minimum_class,
            n_sd=n_sd,
            minimum_stratum=minimum_stratum,
        )
        for aoi, g in groups.items()
    }
    weights = (table["N"] / table["N"].sum()).to_numpy(float)
    group_sizes = {a: float(g["N"].to_numpy().sum()) for a, g in groups.items()}
    whole = sum(group_sizes.values())
    target_zero = standard_error_target(delta, alpha_side, power)
    base = None
    start = minimum_stratum * len(table)
    for total in range(start, int(table["N"].to_numpy().sum()) + 1):
        candidate = np.concatenate(
            [
                allocate_with_minimum(
                    g["N"].to_numpy(float),
                    max(int(round(total * group_sizes[a] / whole)), minima[a]),
                    minimum_stratum,
                )
                for a, g in groups.items()
            ]
        )
        errors = [
            paired_standard_error(weights, table[c].to_numpy(float), candidate)
            for c in pair_columns
        ]
        if max(errors) <= target_zero:
            base = candidate
            break
    if base is None:
        raise ValueError("No hay un tamaño factible para la precisión pedida")

    target = standard_error_target(delta, alpha_side, power, assumed_diff)
    factor = max(
        [1.0]
        + [
            (
                paired_standard_error(
                    weights, table[c].to_numpy(float), base, assumed_diff
                )
                / target
            )
            ** 2
            for c in pair_columns
        ]
    )
    table["n"] = np.ceil(base * factor).astype(int)
    if (table["n"] > table["N"]).any():
        raise ValueError("El reparto supera los píxeles disponibles en un estrato")
    info = {
        "minimos_c1": {str(a): int(v) for a, v in minima.items()},
        "n_base": int(base.sum()),
        "factor": float(factor),
    }
    return table, info


def edge_allocation(n: NDArray, interior: NDArray, edge: NDArray) -> NDArray:
    """Puntos de borde con la misma fracción de muestreo que el par interior."""
    out = np.ceil(n * edge / interior).astype(np.int64)
    return np.minimum(out, edge.astype(np.int64))


def simulate_equivalence_power(
    weights: NDArray,
    disagreement: NDArray,
    n: NDArray,
    *,
    true_diff: float,
    delta: float,
    alpha_side: float,
    reps: int,
    seed: int,
) -> float:
    """Potencia simulada del diseño estratificado para declarar equivalencia.

    En cada estrato se simulan los pares discordantes (multinomial). Si la
    discrepancia de un estrato es menor que ``true_diff``, allí la diferencia
    real es igual a la discrepancia (cota matemática).
    """
    rng = np.random.default_rng(seed)
    estimate, variance = np.zeros(reps), np.zeros(reps)
    for w, psi, nh in zip(weights, disagreement, n, strict=True):
        diff = min(true_diff, float(psi))
        probs = [(psi + diff) / 2, (psi - diff) / 2, 1 - psi]
        counts = rng.multinomial(int(nh), np.clip(probs, 0, 1), size=reps)
        mean = (counts[:, 0] - counts[:, 1]) / nh
        second = (counts[:, 0] + counts[:, 1]) / nh
        estimate += w * mean
        variance += w**2 * (second - mean**2) / (nh - 1)
    half = norm.ppf(1 - alpha_side) * np.sqrt(variance)
    return float(((estimate - half > -delta) & (estimate + half < delta)).mean())


def draw_stratum(
    mask: NDArray[np.bool_], n: int, base_seed: int, *key: str
) -> tuple[NDArray[np.int64], NDArray[np.int64]]:
    """Sorteo sin reemplazo de ``n`` píxeles de un estrato.

    Los candidatos se ordenan por fila y columna y la semilla se deriva con
    ``seed_for(base_seed, *key)``: mismo insumo y semilla, misma muestra.

    Returns:
        (filas, columnas), ordenadas por fila y columna.
    """
    candidates = np.flatnonzero(mask)
    if not 0 <= n <= candidates.size:
        raise ValueError(f"{key}: se piden {n} de {candidates.size} píxeles")
    rng = np.random.default_rng(seed_for(base_seed, *key))
    chosen = np.sort(rng.choice(candidates, size=n, replace=False))
    rows, cols = np.unravel_index(chosen, mask.shape)
    return rows, cols
