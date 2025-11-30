#!/usr/bin/env python3
"""
Prueba rápida del extractor de Tottus con URL de Vacuno.
"""
import json
import sys
from pathlib import Path

# Asegurar path de src
src_path = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(src_path))
sys.path.insert(0, "src")

import requests
from bs4 import BeautifulSoup

from comprarata_mlops.pipelines.scraping.nodes import extract_tottus_products


def main():
    url = "https://www.tottus.cl/tottus-cl/lista/CATG27090/Vacuno"
    print("Probando extracción Tottus en:", url)

    try:
        resp = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        print("Status:", resp.status_code)
        html = resp.text
    except Exception as e:
        print("Error en requests:", e)
        html = ""

    soup = BeautifulSoup(html, "html.parser")
    store_info = {"url": url, "store": "Tottus", "category": "Carnes_y_Pescados"}
    products = extract_tottus_products(soup, store_info)
    print("Productos detectados:", len(products))
    for p in products[:10]:
        print(json.dumps(p, ensure_ascii=False))


if __name__ == "__main__":
    main()
