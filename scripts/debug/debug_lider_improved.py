#!/usr/bin/env python3
"""
Debug mejorado para analizar la estructura de Lider y crear un extractor más robusto
"""

import json
import re

import requests
from bs4 import BeautifulSoup


def debug_lider_improved():
    """Debug mejorado para Lider con análisis más profundo"""
    print("ANALISIS MEJORADO DE LIDER")
    print("=" * 50)

    url = (
        "https://www.lider.cl/supermercado/category/Carnes_y_Pescados/Todas_las_Carnes"
    )

    # Headers realistas
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "es-CL,es;q=0.8,en;q=0.6",
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(response.content, "html.parser")

        print(f"Pagina cargada: {len(response.content)} bytes")

        # 1. Buscar JSON-LD estructurado
        print("\n1. BUSCANDO JSON-LD ESTRUCTURADO...")
        scripts = soup.find_all("script", type="application/ld+json")
        print(f"Scripts JSON-LD encontrados: {len(scripts)}")

        for i, script in enumerate(scripts):
            try:
                data = json.loads(script.string)
                if "@type" in data and "ItemList" in str(data):
                    print(f"Script {i}: ItemList encontrado!")
                    if "itemListElement" in data:
                        items = data["itemListElement"]
                        print(f"Items en JSON-LD: {len(items)}")
                        for j, item in enumerate(items[:3]):
                            if "name" in item:
                                print(f"  Item {j}: {item['name']}")
            except:
                continue

        # 2. Buscar elementos con data attributes específicos
        print("\n2. BUSCANDO ELEMENTOS CON DATA ATTRIBUTES...")
        data_elements = soup.find_all(attrs={"data-testid": True})
        print(f"Elementos con data-testid: {len(data_elements)}")

        # Buscar específicamente elementos de productos
        product_elements = soup.find_all(
            attrs={"data-testid": lambda x: x and "product" in x.lower()}
        )
        print(f"Elementos de productos: {len(product_elements)}")

        for elem in product_elements[:5]:
            testid = elem.get("data-testid", "")
            text = elem.get_text().strip()[:100]
            print(f"  data-testid='{testid}': {text}...")

        # 3. Buscar por clases específicas de productos
        print("\n3. BUSCANDO POR CLASES DE PRODUCTOS...")
        product_classes = [
            "product-card",
            "product-item",
            "product-tile",
            "shelf-item",
            "product",
            "item",
            "card",
            "tile",
        ]

        for class_name in product_classes:
            elements = soup.find_all(
                class_=lambda x: x and class_name in " ".join(x).lower()
            )
            if elements:
                print(f"Clase '{class_name}': {len(elements)} elementos")
                for i, elem in enumerate(elements[:2]):
                    text = elem.get_text().strip()[:100]
                    print(f"  Elemento {i}: {text}...")

        # 4. Buscar en scripts por datos estructurados
        print("\n4. BUSCANDO EN SCRIPTS POR DATOS ESTRUCTURADOS...")
        scripts = soup.find_all("script")

        for i, script in enumerate(scripts):
            if script.string and len(script.string) > 100:
                script_content = script.string

                # Buscar patrones más específicos
                patterns = [
                    r'"name"\s*:\s*"([^"]+)"',  # JSON con name
                    r'"title"\s*:\s*"([^"]+)"',  # JSON con title
                    r'"productName"\s*:\s*"([^"]+)"',  # JSON con productName
                    r'data-name="([^"]+)"',  # HTML data attributes
                    r'data-product-name="([^"]+)"',  # HTML data attributes
                ]

                for pattern in patterns:
                    matches = re.findall(pattern, script_content, re.IGNORECASE)
                    if matches:
                        print(
                            f"Script {i} - Patron '{pattern}': {len(matches)} matches"
                        )
                        for match in matches[:3]:
                            if len(match) > 5 and not match.startswith("expandOnLoad"):
                                print(f"  Match valido: {match[:50]}...")

        # 5. Buscar elementos que contengan precios y nombres juntos
        print("\n5. BUSCANDO ELEMENTOS CON PRECIOS Y NOMBRES...")
        price_elements = soup.find_all(
            string=lambda text: text and "$" in text and any(c.isdigit() for c in text)
        )

        for i, price_text in enumerate(price_elements[:10]):
            # Buscar el elemento padre que contiene este precio
            parent = price_text.parent
            if parent:
                full_text = parent.get_text().strip()
                if len(full_text) > 10 and len(full_text) < 200:
                    print(f"Elemento con precio {i}: {full_text[:80]}...")

        # 6. Guardar HTML para análisis manual
        with open("lider_debug_improved.html", "w", encoding="utf-8") as f:
            f.write(str(soup.prettify()))
        print("\nHTML guardado en 'lider_debug_improved.html'")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    debug_lider_improved()
