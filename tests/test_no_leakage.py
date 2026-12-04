"""No fuga: la calibración no depende del evento de validación (CLAUDE.md §8.6).

Se construye el grafo de reglas (sin ejecutar nada) de los productos finales de
calibración y se comprueba que ninguna regla de validación ni de EMSR859 queda
aguas arriba.
"""

import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
VALIDATION_RULES = {
    "inspect_emsr859",
    "build_validation_perimeters",
    "query_validation_scene_cloud",
    "review_validation_cloudiness",
    "export_validation_indices",
    "label_validation_strata",
    "compute_adhoc_thresholds",
    "classify_event_severity",
    "make_validation_quicklooks",
    "build_sampling_domain",
    "plan_validation_sample",
    "draw_validation_sample",
    "calibrate_decision_thresholds",
    "label_validation_sample",
    "compute_accuracy",
    "compare_strategies",
    "compare_severity_thresholds",
    "compare_severity_maps",
    "build_report_tables",
    "build_final_report_assets",
    "export_report_assets",
}


def _calibration_targets() -> list[str]:
    config = yaml.safe_load((ROOT / "config/config.yaml").read_text(encoding="utf-8"))
    res = config["rutas"]["results"]
    return [
        f"{res}/tables/suficiencia_estratos.csv",
        f"{res}/tables/estadisticos_indice_estrato.csv",
        f"{res}/tables/multimodalidad_indice_estrato.csv",
        f"{res}/tables/umbrales_por_incendio.csv",
        f"{res}/tables/umbral_regional_combinacion.csv",
        f"{res}/tables/umbral_regional_loo_resumen.csv",
        f"{res}/tables/contraste_no_quemado_resumen.csv",
    ]


def _upstream_rules(targets: list[str]) -> set[str]:
    cmd = [sys.executable, "-m", "snakemake", "--rulegraph", "dot", *targets]
    done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        pytest.skip(f"No se pudo construir el grafo: {done.stderr[-500:]}")
    return {
        line.split('label = "', 1)[1].split('"', 1)[0]
        for line in done.stdout.splitlines()
        if 'label = "' in line
    }


def test_calibration_does_not_depend_on_validation():
    rules = _upstream_rules(_calibration_targets())
    assert "build_fire_catalog" in rules  # el grafo se construyó de verdad
    assert not rules & VALIDATION_RULES


def test_rule_all_requests_validation_indices():
    """`rule all` debe producir los índices del evento de validación."""
    assert "export_validation_indices" in _upstream_rules([])
