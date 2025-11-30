"""
Pipeline de scraping para supermercados chilenos
"""

from kedro.pipeline import Node, Pipeline

from .nodes import scrape_chilean_supermarkets


def create_pipeline(**kwargs) -> Pipeline:
    """Crear pipeline de scraping"""

    return Pipeline(
        [
            Node(
                func=scrape_chilean_supermarkets,
                inputs=None,
                outputs="scraped_products",
                name="scrape_chilean_supermarkets",
                tags=["scraping", "data_collection"],
            )
        ]
    )
