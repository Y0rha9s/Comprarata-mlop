import json
import logging
import os
import re
import sys
from datetime import datetime

import requests
from bs4 import BeautifulSoup

# Configurar logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("tottus_debug")

# Añadir el directorio src al path para importar módulos del proyecto
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

# Importar funciones necesarias del proyecto
from comprarata_mlops.utils.logger import get_logger
from comprarata_mlops.utils.scraping_utils import (
    extract_brand,
    extract_stock_from_text,
    extract_unit,
)


def extract_tottus_products(soup, store_info):
    """Extractor específico para Tottus usando BeautifulSoup"""
    products = []

    try:
        logger = get_logger("comprarata.scraping.extractor")
        logger.info(
            "Iniciando extracción de productos de Tottus",
            extra={"event": "extractor_start", "site": "Tottus"},
        )

        # Buscar contenedores de productos
        product_containers = soup.find_all(
            ["div", "article", "li"],
            class_=lambda x: x
            and any(
                word in " ".join(x).lower() if x else ""
                for word in ["product", "item", "card", "tile", "shelf", "grid"]
            ),
        )

        # Si no encontramos contenedores específicos, buscar por patrones de texto
        if not product_containers:
            # Buscar elementos que contengan precios en formato chileno
            price_pattern = r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)"

            # Buscar en todos los elementos que puedan contener productos
            all_elements = soup.find_all(
                ["div", "span", "p", "h1", "h2", "h3", "h4", "h5", "h6"]
            )

            for element in all_elements:
                text = element.get_text().strip()
                if (
                    len(text) > 10 and len(text) < 200
                ):  # Longitud razonable para un producto
                    price_match = re.search(price_pattern, text)
                    if price_match:
                        try:
                            price_str = price_match.group(1)
                            clean_price = price_str.replace(".", "").replace(",", ".")
                            price = float(clean_price)

                            if price > 100:  # Precio mínimo válido
                                # Extraer nombre (texto antes del precio)
                                name = text.split("$")[0].strip()
                                if len(name) > 5:
                                    product = {
                                        "nombre": name,
                                        "precio": price,
                                        "precio_original": 0,
                                        "tienda": store_info["store"],
                                        "categoria": store_info["category"],
                                        "marca": extract_brand(name),
                                        "unidad": extract_unit(name),
                                        "url": store_info["url"],
                                        "disponible": True,
                                        "stock": extract_stock_from_text(text),
                                    }
                                    products.append(product)
                        except (ValueError, TypeError):
                            continue

        # Procesar contenedores encontrados
        for container in product_containers[:50]:  # Limitar a 50 productos
            try:
                text = container.get_text().strip()
                if len(text) > 10 and len(text) < 200:
                    price_match = re.search(
                        r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)", text
                    )
                    if price_match:
                        try:
                            price_str = price_match.group(1)
                            clean_price = price_str.replace(".", "").replace(",", ".")
                            price = float(clean_price)

                            if price > 100:
                                name = text.split("$")[0].strip()
                                if len(name) > 5:
                                    product = {
                                        "nombre": name,
                                        "precio": price,
                                        "precio_original": 0,
                                        "tienda": store_info["store"],
                                        "categoria": store_info["category"],
                                        "marca": extract_brand(name),
                                        "unidad": extract_unit(name),
                                        "url": store_info["url"],
                                        "disponible": True,
                                        "stock": extract_stock_from_text(text),
                                    }
                                    products.append(product)
                        except (ValueError, TypeError):
                            continue
            except Exception:
                continue

        # Buscar datos estructurados JSON-LD
        script_tags = soup.find_all("script", type="application/ld+json")
        for script in script_tags:
            try:
                json_data = json.loads(script.string)
                if isinstance(json_data, dict) and json_data.get("@type") == "Product":
                    name = json_data.get("name")
                    offers = json_data.get("offers", {})
                    price = offers.get("price")
                    if name and price:
                        try:
                            price = float(price)
                            if price > 100:  # Precio mínimo válido
                                product = {
                                    "nombre": name,
                                    "precio": price,
                                    "precio_original": 0,
                                    "tienda": store_info["store"],
                                    "categoria": store_info["category"],
                                    "marca": extract_brand(name),
                                    "unidad": extract_unit(name),
                                    "url": store_info["url"],
                                    "disponible": offers.get("availability", "")
                                    == "http://schema.org/InStock",
                                    "stock": 1,
                                }
                                products.append(product)
                        except (ValueError, TypeError):
                            continue
                elif isinstance(json_data, list):
                    for item in json_data:
                        if isinstance(item, dict) and item.get("@type") == "Product":
                            name = item.get("name")
                            offers = item.get("offers", {})
                            price = offers.get("price")
                            if name and price:
                                try:
                                    price = float(price)
                                    if price > 100:  # Precio mínimo válido
                                        product = {
                                            "nombre": name,
                                            "precio": price,
                                            "precio_original": 0,
                                            "tienda": store_info["store"],
                                            "categoria": store_info["category"],
                                            "marca": extract_brand(name),
                                            "unidad": extract_unit(name),
                                            "url": store_info["url"],
                                            "disponible": offers.get("availability", "")
                                            == "http://schema.org/InStock",
                                            "stock": 1,
                                        }
                                        products.append(product)
                                except (ValueError, TypeError):
                                    continue
            except (json.JSONDecodeError, AttributeError):
                continue

        if products:
            logger.info(
                f"Tottus: {len(products)} productos extraídos",
                extra={
                    "event": "extractor_success",
                    "site": "Tottus",
                    "metrics": {"products": len(products)},
                },
            )
        else:
            logger.warning(
                "No se encontraron productos válidos en Tottus",
                extra={"event": "no_products_found", "site": "Tottus"},
            )

    except Exception as e:
        logger = get_logger("comprarata.scraping.extractor")
        logger.error(
            f"Error en extractor Tottus: {e}",
            extra={"event": "extractor_error", "site": "Tottus"},
        )

    return products


def main():
    # URL de prueba para Tottus
    url = "https://www.tottus.cl/tottus-cl/lista/CATG27572/Papas-y-Zapallos"

    # Información de la tienda
    store_info = {"store": "Tottus", "category": "Papas y Zapallos", "url": url}

    try:
        # Realizar la solicitud HTTP
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Cache-Control": "max-age=0",
        }

        logger.info(f"Realizando solicitud a {url}")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        # Parsear el HTML
        soup = BeautifulSoup(response.text, "html.parser")

        # Guardar el HTML para depuración
        with open("tottus_debug.html", "w", encoding="utf-8") as f:
            f.write(response.text)

        logger.info("HTML guardado en tottus_debug.html")

        # Extraer productos
        products = extract_tottus_products(soup, store_info)

        # Mostrar resultados
        logger.info(f"Se encontraron {len(products)} productos")
        for i, product in enumerate(products[:10], 1):  # Mostrar solo los primeros 10
            logger.info(f"{i}. {product['nombre']} - ${product['precio']}")

        # Guardar resultados en un archivo JSON
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"tottus_products_{timestamp}.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(products, f, ensure_ascii=False, indent=2)

        logger.info(f"Resultados guardados en {output_file}")

        # Calcular métricas de calidad
        valid_names = sum(1 for p in products if len(p["nombre"]) > 5)
        valid_prices = sum(1 for p in products if p["precio"] > 0)

        if products:
            name_quality = (valid_names / len(products)) * 100
            price_quality = (valid_prices / len(products)) * 100
            logger.info(f"Calidad de nombres: {name_quality:.1f}%")
            logger.info(f"Calidad de precios: {price_quality:.1f}%")

    except Exception as e:
        logger.error(f"Error en la ejecución: {e}")


if __name__ == "__main__":
    main()
