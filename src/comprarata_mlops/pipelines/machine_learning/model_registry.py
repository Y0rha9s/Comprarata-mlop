"""MLflow Model Registry para gestión de modelos en producción"""

import mlflow
from mlflow.tracking import MlflowClient


def register_model_to_registry(model_name: str = "price_predictor_rf"):
    """Registrar el último modelo entrenado en MLflow Registry"""

    client = MlflowClient()

    # Obtener el último run del experimento
    experiment = client.get_experiment_by_name("Default")
    runs = client.search_runs(
        experiment_ids=[experiment.experiment_id],
        order_by=["start_time DESC"],
        max_results=1,
    )

    if not runs:
        print("❌ No hay runs disponibles")
        return None

    run_id = runs[0].info.run_id
    print(f"📦 Registrando modelo del run: {run_id}")

    # Registrar modelo
    model_uri = f"runs:/{run_id}/random_forest_model"

    try:
        mv = mlflow.register_model(model_uri, model_name)
        print(f"✅ Modelo registrado: {model_name} versión {mv.version}")

        # Promover a producción
        client.transition_model_version_stage(
            name=model_name, version=mv.version, stage="Production"
        )
        print("✅ Modelo promovido a Producción")

        return mv

    except Exception as e:
        print(f"❌ Error registrando modelo: {e}")
        return None
