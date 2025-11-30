import os
import sys

import pandas as pd

# Asegurar imports estilo repo
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.append(os.path.join(REPO_ROOT, "src"))


def _test_config():
    """Config de prueba enfocada en panadería para Lider y Santa Isabel."""
    return {
        "scraping": {
            "max_pages_per_site": 1,
            "delay_range": {"min": 0.5, "max": 1.0},
            "max_retries": 1,
            "timeout": 10,
            "enabled_sites": {
                "lider": {
                    "name": "Lider",
                    "enabled": True,
                    "urls": [
                        "https://super.lider.cl/browse/panaderia-y-pasteleria/panaderia-granel/tradicional/73535247_87066079_10579506",
                    ],
                },
                "santa_isabel": {
                    "name": "Santa Isabel",
                    "enabled": True,
                    "urls": [
                        "https://www.santaisabel.cl/panaderia-y-pasteleria/panaderia-granel",
                    ],
                },
            },
        },
        "mlflow": {
            "tracking_uri": os.path.join(REPO_ROOT, "mlruns_test"),
            "experiment_name": "comprarata_scraping_test",
            "experiment_per_site": False,
        },
        "data_quality": {
            "min_price": 100,
            "max_price": 100000,
            "min_name_length": 3,
        },
        "logging": {"level": "INFO", "json": True},
    }


def test_scraping_panaderia_lider_santaisabel(monkeypatch):
    """
    Ejecuta el scraper con una configuración mínima enfocada en URLs de panadería.
    Valida que la función corre y devuelve un DataFrame (posiblemente vacío si el sitio se bloquea).
    """

    # Importar módulos del proyecto dentro del test, luego de ajustar sys.path
    from comprarata_mlops.pipelines.scraping import nodes as nodes_mod  # type: ignore
    from comprarata_mlops.pipelines.scraping.nodes import (
        scrape_chilean_supermarkets,  # type: ignore
    )
    from comprarata_mlops.utils.config_manager import (
        ConfigManager as RawConfigManager,  # type: ignore
    )

    # Reemplazar tracker de MLflow por no-op para evitar dependencias externas
    class DummyTracker:
        def __init__(self, *args, **kwargs):
            self.run_id = "dummy"

        def start_run(self, *args, **kwargs):
            return self.run_id

        def log_site_metrics(self, *args, **kwargs):
            pass

        def log_final_metrics(self, *args, **kwargs):
            pass

        def log_quality_metrics(self, *args, **kwargs):
            pass

        def log_error(self, *args, **kwargs):
            pass

        def end_run(self, *args, **kwargs):
            pass

    monkeypatch.setattr(nodes_mod, "ScrapingTracker", DummyTracker)

    # Forzar config de prueba
    monkeypatch.setattr(RawConfigManager, "_load_config", lambda self: _test_config())

    df = scrape_chilean_supermarkets(max_pages=2)

    assert isinstance(df, pd.DataFrame)

    # Si hay datos, validar columnas clave
    if not df.empty:
        for col in ["nombre", "precio", "tienda", "categoria", "url"]:
            assert col in df.columns

    # Debug rápido para revisar en CI
    print(f"rows={len(df)} columns={list(df.columns)}")
