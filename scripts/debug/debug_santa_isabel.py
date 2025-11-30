#!/usr/bin/env python3
"""
Debug específico para Santa Isabel
"""

import os
import sys

import requests
from bs4 import BeautifulSoup

# Agregar path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))


def debug_santa_isabel():
    """Debug específico para Santa Isabel"""
    print("DEBUG SANTA ISABEL")
    print("=" * 30)

    # URLs de Santa Isabel
    urls = [
        "https://www.santaisabel.cl/lacteos-y-quesos/queseria",
        "https://www.santaisabel.cl/carnes-y-pescados",
    ]

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "es-CL,es;q=0.8,en;q=0.6",
    }

    for i, url in enumerate(urls):
        print(f"\n{i+1}. PROBANDO URL: {url}")
        print("-" * 50)

        try:
            response = requests.get(url, headers=headers, timeout=15)
            print(f"Status: {response.status_code}")
            print(f"Tamaño: {len(response.content)} bytes")

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, "html.parser")

                # Buscar elementos de productos
                product_elements = soup.find_all(
                    ["div", "article", "li"],
                    class_=lambda x: x
                    and any(
                        word in " ".join(x).lower()
                        for word in ["product", "item", "card", "tile", "shelf"]
                    ),
                )
                print(f"Elementos de productos encontrados: {len(product_elements)}")

                # Buscar precios
                price_elements = soup.find_all(
                    string=lambda text: text
                    and "$" in text
                    and any(c.isdigit() for c in text)
                )
                print(f"Elementos con precios: {len(price_elements)}")

                # Mostrar algunos precios
                for j, price in enumerate(price_elements[:5]):
                    print(f"  Precio {j+1}: {price.strip()}")

                # Buscar scripts
                scripts = soup.find_all("script")
                print(f"Scripts encontrados: {len(scripts)}")

                # Buscar en scripts por datos
                for script in scripts:
                    if script.string and len(script.string) > 1000:
                        if (
                            "product" in script.string.lower()
                            or "item" in script.string.lower()
                        ):
                            print(
                                f"Script con datos de productos encontrado: {len(script.string)} caracteres"
                            )
                            break

            else:
                print(f"Error: Status {response.status_code}")

        except Exception as e:
            print(f"Error: {e}")

    # Probar el extractor de Santa Isabel
    print("\n3. PROBANDO EXTRACTOR DE SANTA ISABEL")
    print("-" * 50)

    try:
        from comprarata_mlops.pipelines.scraping.nodes import (
            extract_santa_isabel_products,
        )

        # Probar con la primera URL
        url = "https://www.santaisabel.cl/lacteos-y-quesos/queseria"
        response = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(response.content, "html.parser")

        store_info = {
            "store": "Santa Isabel",
            "category": "Lacteos_y_Refrigerados",
            "url": url,
        }

        products = extract_santa_isabel_products(soup, store_info)
        print(f"Productos extraídos: {len(products)}")

        for i, product in enumerate(products[:3]):
            print(f"  {i+1}. {product['nombre'][:50]}... - ${product['precio']}")

    except Exception as e:
        print(f"Error en extractor: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    debug_santa_isabel()
