"""Test del pipeline de Machine Learning completo"""

import sys

import pandas as pd

sys.path.append("src")

from comprarata_mlops.pipelines.feature_engineering.nodes import (
    create_complete_feature_pipeline,
)
from comprarata_mlops.pipelines.machine_learning.nodes import (
    prepare_ml_data,
    train_random_forest,
)


def test_ml_pipeline():
    """Probar pipeline ML con datos de muestra"""

    print("=" * 60)
    print("🧪 TEST: Pipeline Machine Learning Completo")
    print("=" * 60)

    # 1. Datos de muestra (simulando productos scraped)
    sample_data = []

    # Carnes
    for i in range(20):
        sample_data.append(
            {
                "nombre": f"Pollo Pechuga Deshuesada {i+1} kg",
                "precio": 6000 + (i * 200),
                "tienda": "Lider" if i % 2 == 0 else "Jumbo",
                "categoria": "Carnes_y_Pescados",
            }
        )

    # Lácteos
    for i in range(20):
        sample_data.append(
            {
                "nombre": f"Leche Entera {i+1} L",
                "precio": 1000 + (i * 50),
                "tienda": "Lider" if i % 2 == 0 else "Jumbo",
                "categoria": "Lacteos",
            }
        )

    # Bebidas
    for i in range(20):
        sample_data.append(
            {
                "nombre": f"Bebida Cola {i+1} L",
                "precio": 2000 + (i * 100),
                "tienda": "Lider" if i % 2 == 0 else "Jumbo",
                "categoria": "Bebidas",
            }
        )

    df_raw = pd.DataFrame(sample_data)
    print(f"\n✅ Datos cargados: {len(df_raw)} productos")

    # 2. Feature Engineering
    print("\n🔧 Aplicando Feature Engineering...")
    df_features = create_complete_feature_pipeline(df_raw)
    print(f"✅ Features creadas: {len(df_features.columns)} columnas")
    print(f"   Features: {list(df_features.columns)[:10]}...")

    # 3. Preparar datos ML
    print("\n📊 Preparando datos para ML...")
    X, y, feature_names = prepare_ml_data(df_features)
    print(f"✅ Datos preparados: X shape = {X.shape}, y shape = {y.shape}")

    # 4. Entrenar modelo
    print("\n🤖 Entrenando modelo RandomForest...")
    results = train_random_forest(X, y, feature_names)

    # 5. Resultados
    print("\n" + "=" * 60)
    print("📊 RESULTADOS FINALES")
    print("=" * 60)

    metrics = results["metrics"]
    print("\n✅ Métricas del modelo:")
    print(f"   Train RMSE: ${metrics['train_rmse']:.2f}")
    print(f"   Test RMSE: ${metrics['test_rmse']:.2f}")
    print(f"   Test R²: {metrics['test_r2']:.4f}")
    print(f"   CV RMSE: ${metrics['cv_rmse']:.2f}")

    print("\n🎯 Top 5 Features más importantes:")
    print(results["feature_importance"].head())

    print("\n✅ Pipeline ML completado exitosamente!")
    print("🎯 MLflow: http://localhost:5000")

    return results


if __name__ == "__main__":
    try:
        results = test_ml_pipeline()
    except Exception as e:
        print(f"\n❌ Error en el test: {e}")
        import traceback

        traceback.print_exc()
