from kedro.pipeline import Pipeline, node, pipeline

from .nodes import create_product_features_summary, extract_advanced_features


def create_feature_engineering_pipeline(**kwargs) -> Pipeline:
    """Crear pipeline de feature engineering"""

    return pipeline(
        [
            node(
                func=extract_advanced_features,
                inputs="raw_products",
                outputs="products_with_features",
                name="extract_features_node",
            ),
            node(
                func=create_product_features_summary,
                inputs="products_with_features",
                outputs="features_summary",
                name="summarize_features_node",
            ),
        ]
    )
