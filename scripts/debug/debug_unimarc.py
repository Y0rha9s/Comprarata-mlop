import json
import logging
import re
from datetime import datetime

import requests
from bs4 import BeautifulSoup

# Configuración de logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("debug_unimarc")


def extract_brand(name):
    """Extrae la marca del nombre del producto"""
    # Lista de marcas comunes
    common_brands = [
        "Carozzi",
        "Tucapel",
        "Miraflores",
        "Banquete",
        "Cuisine & Co",
        "Unimarc",
    ]

    for brand in common_brands:
        if brand.lower() in name.lower():
            return brand

    # Si no se encuentra una marca conocida, intentar extraer la primera palabra
    words = name.split()
    if words:
        return words[0]

    return "Sin marca"


def extract_unit(name):
    """Extrae la unidad del nombre del producto"""
    # Patrones comunes de unidades
    unit_patterns = [
        r"(\d+)\s*kg",
        r"(\d+)\s*g",
        r"(\d+)\s*ml",
        r"(\d+)\s*l",
        r"(\d+)\s*un",
        r"(\d+)\s*paquete",
    ]

    for pattern in unit_patterns:
        match = re.search(pattern, name.lower())
        if match:
            return match.group(0)

    return "Unidad"


def extract_stock_from_text(text):
    """Extrae información de stock del texto"""
    if "sin stock" in text.lower() or "agotado" in text.lower():
        return 0
    if "último" in text.lower() or "últimas" in text.lower():
        return 1

    # Intentar encontrar un número de stock
    stock_match = re.search(r"stock[:\s]*(\d+)", text.lower())
    if stock_match:
        return int(stock_match.group(1))

    # Por defecto, asumimos que hay stock
    return 1


def extract_unimarc_products(soup, store_info):
    """Extractor específico para Unimarc usando BeautifulSoup"""
    products = []

    try:
        logger.info("Iniciando extracción de productos de Unimarc")

        # Buscar elementos de productos por clases comunes en Unimarc
        product_containers = soup.find_all(
            ["div", "article", "li"],
            class_=lambda x: x
            and any(
                word in " ".join(x).lower() if x else ""
                for word in ["product", "item", "card", "tile", "shelf", "grid"]
            ),
        )

        # Buscar patrones de precios en formato chileno
        price_pattern = r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)"

        # Procesar contenedores encontrados
        for container in product_containers[:50]:  # Limitar a 50 productos
            try:
                text = container.get_text().strip()
                if len(text) > 10 and len(text) < 200:
                    price_match = re.search(price_pattern, text)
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
            except Exception as e:
                logger.error(f"Error procesando contenedor: {e}")
                continue

        # Si no encontramos productos con el método anterior, buscar en todos los elementos
        if not products:
            logger.info(
                "No se encontraron productos en contenedores, buscando en todos los elementos"
            )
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

        if products:
            logger.info(f"Unimarc: {len(products)} productos extraídos")
        else:
            logger.warning("No se encontraron productos válidos en Unimarc")

    except Exception as e:
        logger.error(f"Error en extractor Unimarc: {e}")

    return products


def main():
    # URL de Unimarc para pruebas
    url = "https://www.unimarc.cl/category/despensa/arroz-y-legumbres"

    # Información de la tienda
    store_info = {"store": "Unimarc", "category": "Arroz y Legumbres", "url": url}

    # Headers para evitar bloqueos
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept-Language": "es-ES,es;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Referer": "https://www.unimarc.cl/",
    }

    try:
        # Realizar la solicitud HTTP
        logger.info(f"Obteniendo contenido de {url}")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        # Parsear el HTML
        soup = BeautifulSoup(response.text, "html.parser")

        # Extraer productos
        products = extract_unimarc_products(soup, store_info)

        # Guardar resultados en un archivo JSON
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"unimarc_products_{timestamp}.json"

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(products, f, ensure_ascii=False, indent=2)

        # Calcular métricas de calidad
        total_products = len(products)
        products_with_price = sum(1 for p in products if p["precio"] > 0)
        products_with_name = sum(1 for p in products if len(p["nombre"]) > 5)
        products_with_brand = sum(1 for p in products if p["marca"] != "Sin marca")

        # Mostrar resultados
        logger.info(f"Total de productos extraídos: {total_products}")
        logger.info(
            f"Productos con precio válido: {products_with_price} ({products_with_price/total_products*100:.1f}% si total > 0)"
        )
        logger.info(
            f"Productos con nombre válido: {products_with_name} ({products_with_name/total_products*100:.1f}% si total > 0)"
        )
        logger.info(
            f"Productos con marca identificada: {products_with_brand} ({products_with_brand/total_products*100:.1f}% si total > 0)"
        )
        logger.info(f"Resultados guardados en {output_file}")

    except requests.exceptions.RequestException as e:
        logger.error(f"Error en la solicitud HTTP: {e}")
    except Exception as e:
        logger.error(f"Error inesperado: {e}")


if __name__ == "__main__":
    main()
