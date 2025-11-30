#!/usr/bin/env python3
"""
Extractor mejorado para Lider basado en el análisis de la estructura real
"""

import json
import re

import requests
from bs4 import BeautifulSoup


def extract_lider_products_improved(soup, store_info):
    """Extractor mejorado para Lider.cl basado en análisis real"""
    products = []

    try:
        print("Iniciando extraccion mejorada de Lider...")

        # 1. Buscar en scripts JSON-LD estructurado
        scripts = soup.find_all("script", type="application/ld+json")
        for script in scripts:
            try:
                data = json.loads(script.string)
                if "@type" in data and "ItemList" in data:
                    if "itemListElement" in data:
                        items = data["itemListElement"]
                        print(f"Encontrados {len(items)} items en JSON-LD")

                        for item in items:
                            if "name" in item and "offers" in item:
                                name = item["name"]
                                if "offers" in item and "price" in item["offers"]:
                                    price = float(item["offers"]["price"])

                                    if price > 100:  # Precio mínimo válido
                                        product = {
                                            "nombre": name.strip(),
                                            "precio": price,
                                            "precio_original": 0,
                                            "tienda": store_info["store"],
                                            "categoria": store_info["category"],
                                            "marca": extract_brand_improved(name),
                                            "unidad": extract_unit_improved(name),
                                            "url": store_info["url"],
                                            "disponible": True,
                                            "stock": 99999,
                                        }
                                        products.append(product)
                                        print(
                                            f"Producto JSON-LD: {name[:50]}... - ${price}"
                                        )
            except:
                continue

        # 2. Buscar en scripts por datos estructurados
        if not products:
            print("No se encontraron productos en JSON-LD, buscando en scripts...")
            scripts = soup.find_all("script")

            for script in scripts:
                if script.string and len(script.string) > 1000:
                    script_content = script.string

                    # Buscar patrones más específicos para nombres
                    name_patterns = [
                        r'"name"\s*:\s*"([^"]*(?:pollo|carne|vacuno|cerdo|pescado|salmon|atun|leche|queso|yogurt|pan|arroz|aceite|azucar|harina)[^"]*)"',
                        r'"title"\s*:\s*"([^"]*(?:pollo|carne|vacuno|cerdo|pescado|salmon|atun|leche|queso|yogurt|pan|arroz|aceite|azucar|harina)[^"]*)"',
                        r'"productName"\s*:\s*"([^"]*(?:pollo|carne|vacuno|cerdo|pescado|salmon|atun|leche|queso|yogurt|pan|arroz|aceite|azucar|harina)[^"]*)"',
                    ]

                    names = []
                    for pattern in name_patterns:
                        matches = re.findall(pattern, script_content, re.IGNORECASE)
                        names.extend(matches)

                    # Buscar precios
                    price_pattern = r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)"
                    prices = re.findall(price_pattern, script_content)

                    # Filtrar nombres válidos
                    valid_names = []
                    for name in names:
                        if (
                            len(name) > 5
                            and not name.startswith("expandOnLoad")
                            and not name.startswith("span")
                            and not name.startswith("/content/")
                            and not name.startswith("/browse/")
                            and not name.startswith("Connect")
                            and not name.startswith("DG-SOD")
                        ):
                            valid_names.append(name)

                    print(
                        f"Encontrados {len(valid_names)} nombres validos y {len(prices)} precios"
                    )

                    # Hacer match de nombres y precios
                    for i, (name, price_str) in enumerate(
                        zip(valid_names[:10], prices[:10])
                    ):
                        try:
                            clean_price = price_str.replace(".", "").replace(",", ".")
                            price = float(clean_price)

                            if price > 100:
                                product = {
                                    "nombre": name.strip(),
                                    "precio": price,
                                    "precio_original": 0,
                                    "tienda": store_info["store"],
                                    "categoria": store_info["category"],
                                    "marca": extract_brand_improved(name),
                                    "unidad": extract_unit_improved(name),
                                    "url": store_info["url"],
                                    "disponible": True,
                                    "stock": 99999,
                                }
                                products.append(product)
                                print(f"Producto Script: {name[:50]}... - ${price}")
                        except:
                            continue

        # 3. Buscar en elementos HTML con data attributes
        if not products:
            print("No se encontraron productos en scripts, buscando en HTML...")

            # Buscar elementos con data-testid específicos
            product_elements = soup.find_all(
                attrs={"data-testid": lambda x: x and "product" in x.lower()}
            )

            for elem in product_elements[:10]:
                try:
                    # Buscar nombre en el elemento
                    name_elem = elem.find(
                        ["h1", "h2", "h3", "h4", "h5", "h6", "span", "div"],
                        class_=lambda x: x
                        and any(
                            word in " ".join(x).lower()
                            for word in ["name", "title", "product"]
                        ),
                    )

                    if not name_elem:
                        name_elem = elem.find(
                            "span", string=lambda text: text and len(text) > 5
                        )

                    if name_elem:
                        name = name_elem.get_text().strip()

                        # Buscar precio en el elemento
                        price_elem = elem.find(
                            string=lambda text: text
                            and "$" in text
                            and any(c.isdigit() for c in text)
                        )
                        if price_elem:
                            price_match = re.search(
                                r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)",
                                price_elem,
                            )
                            if price_match:
                                clean_price = (
                                    price_match.group(1)
                                    .replace(".", "")
                                    .replace(",", ".")
                                )
                                price = float(clean_price)

                                if price > 100 and len(name) > 5:
                                    product = {
                                        "nombre": name,
                                        "precio": price,
                                        "precio_original": 0,
                                        "tienda": store_info["store"],
                                        "categoria": store_info["category"],
                                        "marca": extract_brand_improved(name),
                                        "unidad": extract_unit_improved(name),
                                        "url": store_info["url"],
                                        "disponible": True,
                                        "stock": 99999,
                                    }
                                    products.append(product)
                                    print(f"Producto HTML: {name[:50]}... - ${price}")
                except:
                    continue

        print(f"Total productos extraidos: {len(products)}")
        return products

    except Exception as e:
        print(f"Error en extractor mejorado: {e}")
        return []


def extract_brand_improved(product_name):
    """Extraer marca del nombre del producto mejorado"""
    name_lower = (product_name or "").lower()

    # Lista de marcas conocidas
    known_brands = {
        "agrosuper",
        "supercerdo",
        "ariztia",
        "soprole",
        "colun",
        "surlat",
        "san jorge",
        "otto kunz",
        "lucchetti",
        "carozzi",
        "hellmanns",
        "iansa",
        "malloa",
        "qualy",
        "pomarola",
        "san jose",
        "lobos",
    }

    for brand in known_brands:
        if brand in name_lower:
            return brand.title()

    # Si no encuentra marca conocida, tomar la primera palabra que no sea genérica
    words = name_lower.split()
    generic_words = {"pollo", "carne", "vacuno", "cerdo", "pescado", "salmon", "atun"}

    for word in words:
        if word not in generic_words and len(word) > 2:
            return word.title()

    return "Sin marca"


def extract_unit_improved(product_name):
    """Extraer unidad del nombre del producto mejorado"""
    name_lower = product_name.lower()

    if "kg" in name_lower or "kilo" in name_lower:
        return "KG"
    elif any(unit in name_lower for unit in ["ml", "cc", "litro"]):
        return "ML"
    elif any(unit in name_lower for unit in ["gr", "gramo"]):
        return "GR"
    elif any(unit in name_lower for unit in ["unidad", "u", "un"]):
        return "UN"
    else:
        return "UN"


# Test del extractor mejorado
if __name__ == "__main__":
    url = (
        "https://www.lider.cl/supermercado/category/Carnes_y_Pescados/Todas_las_Carnes"
    )

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "es-CL,es;q=0.8,en;q=0.6",
    }

    response = requests.get(url, headers=headers, timeout=15)
    soup = BeautifulSoup(response.content, "html.parser")

    store_info = {"store": "Lider", "category": "Carnes_y_Pescados", "url": url}

    products = extract_lider_products_improved(soup, store_info)

    print("\nRESULTADOS FINALES:")
    print(f"Total productos: {len(products)}")

    for i, product in enumerate(products[:5]):
        print(
            f"{i+1}. {product['nombre'][:60]}... - ${product['precio']} ({product['marca']})"
        )
