from datetime import datetime

import mlflow
import mlflow.sklearn

from .config_manager import ConfigManager
from .logger import get_logger


class ScrapingTracker:
    """MLflow tracker para runs de scraping con configuración dinámica."""

    def __init__(self, site_name: str | None = None):
        self.logger = get_logger("comprarata.mlflow")
        config = ConfigManager()
        params_all = config.params
        tracking_cfg = params_all.get("mlflow", {})
        self.scraping_cfg = params_all.get("scraping", {})

        self.mlflow_config = {
            "tracking_uri": tracking_cfg.get("tracking_uri", "http://127.0.0.1:5000"),
            "experiment_name": tracking_cfg.get(
                "experiment_name", "comprarata_scraping"
            ),
            "experiment_per_site": tracking_cfg.get("experiment_per_site", True),
        }

        # Configurar MLflow
        mlflow.set_tracking_uri(self.mlflow_config["tracking_uri"])

        # Resolver nombre de experimento
        if self.mlflow_config["experiment_per_site"] and site_name:
            experiment_name = f"{self.mlflow_config['experiment_name']}/{site_name}"
        else:
            experiment_name = self.mlflow_config["experiment_name"]

        try:
            experiment = mlflow.get_experiment_by_name(experiment_name)
            if experiment is None:
                mlflow.create_experiment(experiment_name)
        except Exception as e:
            self.logger.warning(f"No se pudo asegurar experimento MLflow: {e}")

        mlflow.set_experiment(experiment_name)

        self.run_id = None
        self.start_time = None
        self.current_site = site_name

    def start_run(self, run_name: str | None = None):
        """Iniciar run de MLflow y registrar parámetros de scraping desde config."""
        if run_name is None:
            base = self.current_site or "scraping_run"
            run_name = f"{base}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        self.run_id = mlflow.start_run(run_name=run_name).info.run_id
        self.start_time = datetime.now()

        # Log parámetros desde configuración
        delay_cfg = self.scraping_cfg.get("delay_range", {"min": 4, "max": 10})
        sites_cfg = self.scraping_cfg.get("sites", {})
        enabled_sites = [k for k, v in sites_cfg.items() if v.get("enabled", False)]
        mlflow.log_params(
            {
                "max_pages_per_site": self.scraping_cfg.get("max_pages_per_site", 3),
                "delay_min": delay_cfg.get("min", 4),
                "delay_max": delay_cfg.get("max", 10),
                "max_retries": self.scraping_cfg.get("max_retries", 3),
                "timeout": self.scraping_cfg.get("timeout", 15),
                "enabled_sites": ",".join(enabled_sites) if enabled_sites else "",
            }
        )

        if self.current_site:
            mlflow.set_tag("site", self.current_site)

        return self.run_id

    def log_site_metrics(
        self, site_name, products_found, success_rate, duration_seconds
    ):
        """Log métricas por sitio"""
        if not self.run_id:
            return

        mlflow.log_metrics(
            {
                f"{site_name}_products_found": products_found,
                f"{site_name}_success_rate": success_rate,
                f"{site_name}_duration_seconds": duration_seconds,
            }
        )

    def log_final_metrics(
        self,
        total_products,
        total_sites_attempted,
        successful_sites,
        total_duration,
        products_saved_to_db,
    ):
        """Log métricas finales del run"""
        if not self.run_id:
            return

        mlflow.log_metrics(
            {
                "total_products_scraped": total_products,
                "total_sites_attempted": total_sites_attempted,
                "successful_sites": successful_sites,
                "overall_success_rate": (
                    successful_sites / total_sites_attempted
                    if total_sites_attempted > 0
                    else 0
                ),
                "total_duration_seconds": total_duration,
                "products_saved_to_db": products_saved_to_db,
                "products_per_minute": (
                    (total_products / (total_duration / 60))
                    if total_duration > 0
                    else 0
                ),
            }
        )

    def log_quality_metrics(
        self, valid_products, invalid_products, avg_price, price_range
    ):
        """Log métricas de calidad de datos"""
        if not self.run_id:
            return

        total = valid_products + invalid_products
        mlflow.log_metrics(
            {
                "data_quality_rate": valid_products / total if total > 0 else 0,
                "invalid_products": invalid_products,
                "avg_price": avg_price,
                "price_range_min": price_range[0] if price_range else 0,
                "price_range_max": price_range[1] if price_range else 0,
            }
        )

    def log_error(self, error_message, error_type="scraping_error"):
        """Log errores"""
        if not self.run_id:
            return

        mlflow.log_param(
            f"error_{error_type}", str(error_message)[:250]
        )  # Limitar longitud

    def end_run(self, status="FINISHED"):
        """Finalizar run"""
        if not self.run_id:
            return

        if self.start_time:
            duration = (datetime.now() - self.start_time).total_seconds()
            mlflow.log_metric("run_duration_seconds", duration)

        mlflow.log_param("run_status", status)
        mlflow.end_run()

        print(f"MLflow run completed: {self.run_id}")
        self.run_id = None
        self.start_time = None
