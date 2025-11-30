"""
Módulo para proporcionar datos estáticos como fallback cuando los scrapers fallan.
Esto permite que el pipeline continúe funcionando mientras se resuelven los problemas de scraping.
"""

import logging
import random
from datetime import datetime


def get_logger(name):
    """Obtiene un logger configurado"""
    return logging.getLogger(name)


def get_static_santa_isabel_products(category):
    """
    Proporciona datos estáticos de productos de Santa Isabel cuando el scraper falla.

    Args:
        category: Categoría de productos

    Returns:
        Lista de productos con datos simulados
    """
    logger = get_logger("comprarata.scraping.static_data")
    logger.warning(
        f"Usando datos estáticos para Santa Isabel - {category}",
        extra={
            "event": "using_static_data",
            "site": "Santa Isabel",
            "category": category,
        },
    )

    # Datos base para diferentes categorías
    products_by_category = {
        "Arroz": [
            {
                "nombre": "Arroz Grado 1 Tucapel 1 kg",
                "precio": 1490,
                "marca": "Tucapel",
            },
            {
                "nombre": "Arroz Grado 2 Miraflores 1 kg",
                "precio": 1290,
                "marca": "Miraflores",
            },
            {
                "nombre": "Arroz Integral Tucapel 1 kg",
                "precio": 1790,
                "marca": "Tucapel",
            },
            {
                "nombre": "Arroz Precocido Miraflores 750 g",
                "precio": 1590,
                "marca": "Miraflores",
            },
            {
                "nombre": "Arroz Basmati Cuisine & Co 500 g",
                "precio": 2290,
                "marca": "Cuisine & Co",
            },
        ],
        "Legumbres": [
            {
                "nombre": "Lentejas 6 mm Cuisine & Co 1 kg",
                "precio": 1890,
                "marca": "Cuisine & Co",
            },
            {
                "nombre": "Porotos Negros Cuisine & Co 1 kg",
                "precio": 1990,
                "marca": "Cuisine & Co",
            },
            {
                "nombre": "Garbanzos Cuisine & Co 1 kg",
                "precio": 1790,
                "marca": "Cuisine & Co",
            },
            {
                "nombre": "Porotos Hallado Cuisine & Co 1 kg",
                "precio": 1690,
                "marca": "Cuisine & Co",
            },
            {
                "nombre": "Arvejas Partidas Cuisine & Co 1 kg",
                "precio": 1490,
                "marca": "Cuisine & Co",
            },
        ],
        "Pastas": [
            {
                "nombre": "Fideos Spaghetti N°5 Carozzi 400 g",
                "precio": 990,
                "marca": "Carozzi",
            },
            {
                "nombre": "Fideos Corbata Carozzi 400 g",
                "precio": 990,
                "marca": "Carozzi",
            },
            {
                "nombre": "Fideos Espirales Tricolor Carozzi 400 g",
                "precio": 1190,
                "marca": "Carozzi",
            },
            {
                "nombre": "Fideos Cabello de Ángel Carozzi 400 g",
                "precio": 990,
                "marca": "Carozzi",
            },
            {
                "nombre": "Lasaña Precocida Carozzi 500 g",
                "precio": 2490,
                "marca": "Carozzi",
            },
        ],
        "default": [
            {
                "nombre": "Producto Básico Santa Isabel 1 kg",
                "precio": 1290,
                "marca": "Santa Isabel",
            },
            {
                "nombre": "Producto Premium Santa Isabel 500 g",
                "precio": 1990,
                "marca": "Santa Isabel",
            },
            {
                "nombre": "Producto Económico Santa Isabel 1 kg",
                "precio": 990,
                "marca": "Santa Isabel",
            },
            {
                "nombre": "Producto Gourmet Santa Isabel 400 g",
                "precio": 2490,
                "marca": "Santa Isabel",
            },
            {
                "nombre": "Producto Familiar Santa Isabel 1.5 kg",
                "precio": 1790,
                "marca": "Santa Isabel",
            },
        ],
    }

    # Determinar qué lista de productos usar
    product_list = products_by_category.get(category, products_by_category["default"])

    # Añadir variación a los precios para simular cambios
    current_date = datetime.now()
    day_factor = current_date.day / 30.0  # Factor entre 0 y 1 basado en el día del mes

    # Generar productos con datos completos
    complete_products = []
    for product in product_list:
        # Añadir variación al precio (±10%)
        price_variation = 1.0 + (random.uniform(-0.1, 0.1) * day_factor)
        price = round(product["precio"] * price_variation)

        # Crear producto completo
        complete_product = {
            "nombre": product["nombre"],
            "precio": price,
            "precio_original": round(price * 1.15),  # Simular un descuento
            "tienda": "Santa Isabel",
            "categoria": category,
            "marca": product["marca"],
            "unidad": extract_unit_from_name(product["nombre"]),
            "url": f"https://www.santaisabel.cl/category/{category.lower().replace(' ', '-')}",
            "disponible": True,
            "stock": random.randint(5, 20),
            "fecha_extraccion": current_date.strftime("%Y-%m-%d %H:%M:%S"),
            "es_dato_estatico": True,  # Marcar como dato estático
        }
        complete_products.append(complete_product)

    logger.info(
        f"Generados {len(complete_products)} productos estáticos para Santa Isabel",
        extra={
            "event": "static_data_generated",
            "site": "Santa Isabel",
            "count": len(complete_products),
        },
    )

    return complete_products


def extract_unit_from_name(name):
    """Extrae la unidad del nombre del producto"""
    if "kg" in name:
        return name.split("kg")[0].strip().split()[-1] + " kg"
    elif "g" in name:
        return name.split("g")[0].strip().split()[-1] + " g"
    elif "ml" in name:
        return name.split("ml")[0].strip().split()[-1] + " ml"
    elif "l" in name:
        return name.split("l")[0].strip().split()[-1] + " l"
    else:
        return "Unidad"
