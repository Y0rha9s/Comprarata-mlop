"""Pipeline de Machine Learning para predicción de precios"""

from kedro.pipeline import Pipeline, node, pipeline

from .nodes import prepare_ml_data, train_random_forest


def create_pipeline(**kwargs) -> Pipeline:
    """Crear pipeline de machine learning"""

    return pipeline(
        [
            node(
                func=prepare_ml_data,
                inputs="products_with_features",  # Output del feature engineering
                outputs=["X_train_data", "y_train_data", "feature_names"],
                name="prepare_ml_data_node",
            ),
            node(
                func=train_random_forest,
                inputs=["X_train_data", "y_train_data", "feature_names"],
                outputs="model_results",
                name="train_random_forest_node",
            ),
        ]
    )
