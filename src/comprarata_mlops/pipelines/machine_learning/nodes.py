"""Nodos para el pipeline de Machine Learning"""

from datetime import datetime

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import cross_val_score, train_test_split


def prepare_ml_data(df_features: pd.DataFrame) -> tuple:
    """Preparar datos para entrenamiento ML"""

    print(f"📊 Preparando datos ML - Total registros: {len(df_features)}")

    # Features numéricas disponibles
    feature_columns = [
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

    # Filtrar solo columnas existentes
    available_features = [col for col in feature_columns if col in df_features.columns]
    print(f"✅ Features disponibles: {len(available_features)}")

    # Preparar X e y
    X = df_features[available_features].fillna(0)
    y = df_features["precio"]

    # Remover outliers extremos (1% y 99%)
    q1, q3 = y.quantile([0.01, 0.99])
    mask = (y >= q1) & (y <= q3)
    X = X[mask]
    y = y[mask]

    print(f"🔍 Datos después de remover outliers: {len(X)}")

    return X, y, available_features


def train_random_forest(
    X: pd.DataFrame, y: pd.Series, feature_names: list, params: dict = None
) -> dict:
    """Entrenar modelo RandomForest con tracking MLflow"""

    mlflow.set_tracking_uri("file:./mlflow_tracking")
    mlflow.set_experiment("ml_price_prediction")

    if params is None:
        params = {
            "n_estimators": 100,
            "max_depth": 10,
            "min_samples_split": 5,
            "min_samples_leaf": 2,
            "random_state": 42,
        }

    print(f"🤖 Entrenando RandomForest con {len(X)} muestras...")

    # Split train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # Iniciar MLflow run
    with mlflow.start_run(
        run_name=f"rf_price_prediction_{datetime.now().strftime('%Y%m%d_%H%M')}"
    ):

        # Log parámetros
        mlflow.log_params(params)
        mlflow.log_param("train_samples", len(X_train))
        mlflow.log_param("test_samples", len(X_test))
        mlflow.log_param("n_features", X.shape[1])

        # Entrenar modelo
        model = RandomForestRegressor(**params)
        model.fit(X_train, y_train)

        # Predicciones
        y_pred_train = model.predict(X_train)
        y_pred_test = model.predict(X_test)

        # Métricas Train
        train_rmse = np.sqrt(mean_squared_error(y_train, y_pred_train))
        train_mae = mean_absolute_error(y_train, y_pred_train)
        train_r2 = r2_score(y_train, y_pred_train)

        # Métricas Test
        test_rmse = np.sqrt(mean_squared_error(y_test, y_pred_test))
        test_mae = mean_absolute_error(y_test, y_pred_test)
        test_r2 = r2_score(y_test, y_pred_test)

        # Cross-validation
        cv_scores = cross_val_score(
            model, X_train, y_train, cv=5, scoring="neg_mean_squared_error"
        )
        cv_rmse = np.sqrt(-cv_scores.mean())

        # Log métricas a MLflow
        mlflow.log_metrics(
            {
                "train_rmse": train_rmse,
                "train_mae": train_mae,
                "train_r2": train_r2,
                "test_rmse": test_rmse,
                "test_mae": test_mae,
                "test_r2": test_r2,
                "cv_rmse": cv_rmse,
            }
        )

        # Feature importance
        feature_importance = pd.DataFrame(
            {"feature": feature_names, "importance": model.feature_importances_}
        ).sort_values("importance", ascending=False)

        print("\n📈 Métricas del modelo:")
        print(f"  Train RMSE: ${train_rmse:.2f}")
        print(f"  Test RMSE: ${test_rmse:.2f}")
        print(f"  Test R²: {test_r2:.4f}")
        print(f"  CV RMSE: ${cv_rmse:.2f}")

        print("\n🎯 Top 5 features importantes:")
        print(feature_importance.head())

        # Guardar modelo en MLflow
        # Guardar modelo en MLflow con configuración completa
        print("💾 Guardando modelo en MLflow...")
        mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path="random_forest_model",
            registered_model_name="price_predictor_rf",
        )
        print("✅ Modelo guardado exitosamente")

        # Retornar resultados
        results = {
            "model": model,
            "metrics": {
                "train_rmse": train_rmse,
                "test_rmse": test_rmse,
                "test_r2": test_r2,
                "cv_rmse": cv_rmse,
            },
            "feature_importance": feature_importance,
            "predictions_test": y_pred_test,
            "y_test": y_test,
        }

        return results
