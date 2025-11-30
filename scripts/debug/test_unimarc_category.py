import os
import sys
from typing import Dict, List

import requests
from bs4 import BeautifulSoup

# Asegurar que el paquete del proyecto esté en el path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from comprarata_mlops.pipelines.scraping.nodes import (
    extract_unimarc_products,  # type: ignore
)


def run_test(url: str) -> List[Dict]:
    store_info = {
        "store": "Unimarc",
        "category": "Fiambres_y_Embutidos",
        "url": url,
    }

    html = ""
    status = "ERR"
    try:
        resp = requests.get(
            url,
            timeout=30,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0 Safari/537.36"
                )
            },
        )
        status = str(resp.status_code)
        html = resp.text if resp.ok else ""
    except Exception:
        pass

    soup = BeautifulSoup(html, "html.parser")
    products = extract_unimarc_products(soup, store_info)
    return products


if __name__ == "__main__":
    test_url = "https://www.unimarc.cl/category/quesos-y-fiambres/fiambres-y-embutidos"
    products = run_test(test_url)
    print("URL:", test_url)
    print("Productos encontrados:", len(products))
    print("Muestra nombres:", [p.get("nombre") for p in products[:10]])
