"""
Data loader robusto para dashboard - maneja errores
"""

import warnings
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List

import mlflow
import pandas as pd
import requests

# Suprimir warnings de MLflow
warnings.filterwarnings("ignore")


class DashboardDataLoader:
    def __init__(self):
        # Configurar MLflow
        project_root = Path(__file__).parent.parent.parent.parent.parent
        mlflow_path = project_root / "mlflow_tracking"
        mlflow_uri = f"file:///{mlflow_path.absolute()}"
        mlflow.set_tracking_uri(mlflow_uri)

        # Configurar API
        self.api_base_url = "https://comprarata.cl/api/endpoints"
        self.api_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

        # Cache para evitar llamadas repetidas
        self._cache = {}

    def test_database_connection(self) -> bool:
        """Test de conexión a API externa con timeout"""
        try:
            response = requests.get(
                f"{self.api_base_url}/stats.php", headers=self.api_headers, timeout=10
            )
            if response.status_code == 200:
                return True
        except Exception as e:
            print(f"API no disponible: {str(e)[:50]}...")
            return False

        return False

    def get_database_stats(self) -> Dict:
        """Estadísticas de la BD externa via API - con fallback"""
        if not self.test_database_connection():
            return {
                "tables": ["productos"],
                "total_products_db": 0,
                "latest_entry": "API no disponible",
                "status": "offline",
            }

        try:
            response = requests.get(
                f"{self.api_base_url}/stats.php", headers=self.api_headers, timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                stats_data = data.get("stats", {})

                stats = {
                    "tables": ["productos"],
                    "total_products_db": stats_data.get("total_productos", 0),
                    "latest_entry": stats_data.get("ultimo_scraping", "N/A"),
                    "status": "online",
                }

                return stats
            else:
                return {
                    "tables": ["productos"],
                    "total_products_db": 0,
                    "latest_entry": f"Error API: {response.status_code}",
                    "status": "error",
                }

        except Exception as e:
            print(f"Error stats API: {str(e)[:50]}...")
            return {
                "tables": ["productos"],
                "total_products_db": 0,
                "latest_entry": "Error API",
                "status": "error",
            }

    def get_mlflow_experiments(self) -> List[Dict]:
        """Obtener experimentos MLflow - filtrar corruptos"""
        try:
            experiments = mlflow.search_experiments()
            valid_experiments = []

            for exp in experiments:
                # Filtrar experimentos válidos
                if exp.name and exp.name != "artifacts" and exp.experiment_id != "0":
                    valid_experiments.append(
                        {
                            "experiment_id": exp.experiment_id,
                            "name": exp.name,
                            "lifecycle_stage": exp.lifecycle_stage,
                            "creation_time": exp.creation_time,
                        }
                    )

            return valid_experiments

        except Exception as e:
            print(f"Error MLflow experiments: {e}")
            return []

    def get_recent_runs(self, days: int = 7) -> pd.DataFrame:
        """Obtener runs recientes - más robusto"""
        try:
            # Obtener experimentos válidos
            experiments = self.get_mlflow_experiments()
            if not experiments:
                return pd.DataFrame()

            # Buscar en experimentos válidos
            exp_ids = [exp["experiment_id"] for exp in experiments]

            since_date = datetime.now() - timedelta(days=days)
            since_timestamp = int(since_date.timestamp() * 1000)

            runs = mlflow.search_runs(
                experiment_ids=exp_ids,
                filter_string=f"attribute.start_time >= {since_timestamp}",
                order_by=["start_time DESC"],
                max_results=50,
            )

            if runs.empty:
                print(f"No hay runs en los últimos {days} días")
            else:
                print(f"Encontrados {len(runs)} runs válidos")

            return runs

        except Exception as e:
            print(f"Error obteniendo runs: {e}")
            return pd.DataFrame()

    def get_scraping_summary(self) -> Dict:
        """Resumen robusto con fallbacks"""
        # Datos de MLflow
        runs_df = self.get_recent_runs(days=1)

        # Datos de BD
        db_stats = self.get_database_stats()

        summary = {
            "total_products_mlflow": 0,
            "total_products_db": db_stats.get("total_products_db", 0),
            "avg_success_rate": 0.0,
            "last_update": "N/A",
            "total_runs": len(runs_df),
            "db_status": db_stats.get("status", "unknown"),
            "db_tables": db_stats.get("tables", []),
            "latest_db_entry": db_stats.get("latest_entry", "N/A"),
        }

        if not runs_df.empty:
            # Buscar métricas en las columnas
            metric_cols = [col for col in runs_df.columns if col.startswith("metrics.")]

            # Intentar encontrar productos scrapeados
            product_metrics = [col for col in metric_cols if "product" in col.lower()]
            if product_metrics:
                summary["total_products_mlflow"] = int(
                    runs_df[product_metrics[0]].sum()
                )

            # Intentar encontrar success rate
            success_metrics = [col for col in metric_cols if "success" in col.lower()]
            if success_metrics:
                summary["avg_success_rate"] = round(
                    runs_df[success_metrics[0]].mean() * 100, 2
                )

            # Última actualización
            if "start_time" in runs_df.columns:
                last_time = pd.to_datetime(runs_df["start_time"].max())
                summary["last_update"] = last_time.strftime("%Y-%m-%d %H:%M")

        return summary

    def health_check(self) -> Dict:
        """Check completo con detalles"""
        health = {
            "mlflow_accessible": False,
            "database_accessible": False,
            "recent_runs": False,
            "experiments_count": 0,
            "details": {},
        }

        # Test MLflow
        try:
            experiments = self.get_mlflow_experiments()
            health["mlflow_accessible"] = True
            health["experiments_count"] = len(experiments)
            health["details"]["mlflow"] = f"{len(experiments)} experimentos válidos"
        except Exception as e:
            health["details"]["mlflow"] = f"Error: {str(e)[:50]}..."

        # Test BD
        health["database_accessible"] = self.test_database_connection()
        if health["database_accessible"]:
            health["details"]["database"] = "Conexión exitosa"
        else:
            health["details"]["database"] = "No se puede conectar"

        # Test runs
        try:
            runs = self.get_recent_runs(days=1)
            health["recent_runs"] = not runs.empty
            health["details"]["runs"] = f"{len(runs)} runs en último día"
        except Exception as e:
            health["details"]["runs"] = f"Error: {str(e)[:50]}..."

        return health
