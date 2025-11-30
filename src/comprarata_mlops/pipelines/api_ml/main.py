"""FastAPI para servir modelos ML de predicción de precios"""

import os
import sys

import mlflow
import mlflow.sklearn
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
)

from src.comprarata_mlops.pipelines.api_ml.schemas import (
    HealthCheck,
    PricePrediction,
    ProductFeatures,
)
from src.comprarata_mlops.pipelines.feature_engineering.nodes import (
    create_complete_feature_pipeline,
)

# Inicializar FastAPI
app = FastAPI(
    title="ComparaRata ML API",
    description="API para predicción de precios de productos usando ML",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Variables globales para el modelo
MODEL = None
FEATURE_NAMES = None


@app.on_event("startup")
async def load_model():
    """Cargar modelo al iniciar la API"""
    global MODEL, FEATURE_NAMES

    try:
        # Configurar MLflow
        mlflow.set_tracking_uri("file:./mlflow_tracking")

        # Cargar modelo desde Model Registry
        model_name = "price_predictor_rf"
        model_version = "1"  # O "latest" para la última versión

        model_uri = f"models:/{model_name}/{model_version}"
        MODEL = mlflow.sklearn.load_model(model_uri)

        print(f"[OK] Modelo cargado: {model_name} version {model_version}")

        # Features esperadas
        FEATURE_NAMES = [
            "price_per_unit",
            "nombre_length",
            "word_count",
            "extraction_hour",
            "extraction_day_of_week",
            "is_weekend",
            "month",
            "quarter",
            "is_holiday_season",
            "is_summer",
            "is_winter",
            "products_in_store",
            "available_in_stores",
            "price_rank",
            "has_numbers",
            "has_special_chars",
            "uppercase_ratio",
            "is_premium",
            "is_diet",
            "is_organic",
        ]

    except Exception as e:
        print(f"[ERROR] Error cargando modelo: {e}")
        import traceback

        traceback.print_exc()
        MODEL = None


@app.get("/", response_model=HealthCheck)
async def health_check():
    """Health check de la API"""
    return {
        "status": "healthy" if MODEL is not None else "unhealthy",
        "model_loaded": MODEL is not None,
        "model_version": "1.0" if MODEL is not None else None,
    }


@app.post("/predict", response_model=PricePrediction)
async def predict_price(product: ProductFeatures):
    """Predecir precio de un producto"""

    if MODEL is None:
        raise HTTPException(status_code=503, detail="Modelo no cargado")

    try:
        # Convertir a DataFrame
        df = pd.DataFrame(
            [
                {
                    "nombre": product.nombre,
                    "precio": 0,  # Placeholder, se va a predecir
                    "tienda": product.tienda,
                    "categoria": product.categoria or "General",
                }
            ]
        )

        # Aplicar feature engineering
        df_features = create_complete_feature_pipeline(df)

        # Extraer solo las features que el modelo espera
        X = df_features[FEATURE_NAMES].fillna(0)

        # Predecir
        precio_predicho = MODEL.predict(X)[0]

        # Calcular confianza (simplificado)
        confianza = 0.85  # Placeholder, se puede mejorar

        return {
            "producto": product.nombre,
            "precio_predicho": round(precio_predicho, 2),
            "confianza": confianza,
            "features_usadas": FEATURE_NAMES,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en predicción: {str(e)}")


@app.get("/model-info")
async def get_model_info():
    """Obtener información del modelo cargado"""

    if MODEL is None:
        raise HTTPException(status_code=503, detail="Modelo no cargado")

    return {
        "model_type": type(MODEL).__name__,
        "features_count": len(FEATURE_NAMES),
        "features": FEATURE_NAMES,
        "parameters": MODEL.get_params() if hasattr(MODEL, "get_params") else {},
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
