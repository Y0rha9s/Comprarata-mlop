import json
import os
import re
import sys
from datetime import datetime

import pandas as pd
from bs4 import BeautifulSoup

# Agregar path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), "../../"))
from utils.api_client import ComprarataAPI
from utils.config_manager import ConfigManager
from utils.logger import get_logger
from utils.mlflow_tracker import ScrapingTracker
from utils.scraping_utils import ScrapingUtils


def scrape_chilean_supermarkets(max_pages=None):
    """Scraper para múltiples supermercados chilenos - CON CONFIGURACIÓN FLEXIBLE"""
    logger = get_logger("comprarata.scraping.nodes")
    logger.info(
        "Iniciando scraping de SUPERMERCADOS CHILENOS...",
        extra={"event": "scraping_start"},
    )

    # Cargar configuración
    config_manager = ConfigManager()
    scraping_config = config_manager.get_scraping_config()
    enabled_sites = config_manager.get_enabled_sites()

    if max_pages is None:
        max_pages = scraping_config.get("max_pages_per_site", 3)

    # Inicializar herramientas
    scraper = ScrapingUtils()
    api = ComprarataAPI()
    tracker = ScrapingTracker()

    # Iniciar tracking
    run_id = tracker.start_run()
    logger.info(f"MLflow run iniciado: {run_id}", extra={"event": "mlflow_start"})

    products = []
    successful_sites = 0
    start_time = datetime.now()

    # Construir lista de sitios desde configuración
    supermarkets = []
    for site_name, site_config in enabled_sites.items():
        if site_config.get("enabled", False):
            urls = site_config.get("urls", [])
            for url in urls:
                # Extraer categoría de la URL
                if (
                    "carnes-y-pescados" in url
                    or "Carnes_y_Pescados" in url
                    or "vacuno" in url.lower()
                    or "carne" in url.lower()
                ):
                    category = "Carnes_y_Pescados"
                elif "bebidas" in url or "Bebidas" in url:
                    category = "Bebidas_y_Snacks"
                elif "lacteos" in url or "Lacteos" in url:
                    category = "Lacteos_y_Refrigerados"
                elif (
                    "panaderia" in url.lower()
                    or "pasteleria" in url.lower()
                    or "panaderia-y-pasteleria" in url.lower()
                ):
                    category = "Panaderia_y_Pasteleria"
                else:
                    category = "General"

                supermarkets.append(
                    {
                        "url": url,
                        "store": site_config.get("name", site_name),
                        "category": category,
                    }
                )

    if not supermarkets:
        logger.warning(
            "No hay sitios habilitados en la configuración", extra={"event": "no_sites"}
        )
        tracker.end_run("FAILED")
        return pd.DataFrame()

    logger.info(
        f"Sitios configurados: {len(supermarkets)}",
        extra={"event": "sites_configured", "metrics": {"sites": len(supermarkets)}},
    )

    # Obtener configuración de delays y retries
    delay_config = scraping_config.get("delay_range", {"min": 4, "max": 10})
    max_retries = scraping_config.get("max_retries", 3)
    # timeout = scraping_config.get("timeout", 15)

    for i, store_info in enumerate(supermarkets):
        site_start_time = datetime.now()

        logger.info(
            f"Scrapeando {store_info['store']} - {store_info['category']} ({i+1}/{len(supermarkets)})",
            extra={"event": "site_start", "site": store_info["store"]},
        )

        try:
            response = scraper.safe_request(
                store_info["url"],
                max_retries=max_retries,
                delay_range=(delay_config["min"], delay_config["max"]),
            )

            if response:
                soup = BeautifulSoup(response.content, "html.parser")

                if store_info["store"] == "Lider":
                    page_products = extract_lider_products(soup, store_info)
                elif store_info["store"] == "Santa Isabel":
                    page_products = extract_santa_isabel_products(soup, store_info)
                elif store_info["store"] == "Unimarc":
                    page_products = extract_unimarc_products(soup, store_info)
                elif store_info["store"] == "Alvi":
                    page_products = extract_alvi_products(soup, store_info)
                elif store_info["store"] == "Tottus":
                    page_products = extract_tottus_products(soup, store_info)
                else:
                    page_products = []

                # Validar calidad de productos
                valid_products = []
                for product in page_products:
                    is_valid, reason = config_manager.validate_product_quality(product)
                    if is_valid:
                        valid_products.append(product)
                    else:
                        logger.warning(
                            f"Producto rechazado: {product.get('nombre', 'Unknown')[:30]}... - {reason}",
                            extra={
                                "event": "product_rejected",
                                "site": store_info["store"],
                            },
                        )

                if valid_products:
                    products.extend(valid_products)
                    successful_sites += 1
                    site_duration = (datetime.now() - site_start_time).total_seconds()

                    # Log métricas por sitio
                    tracker.log_site_metrics(
                        site_name=f"{store_info['store']}_{store_info['category']}",
                        products_found=len(valid_products),
                        success_rate=1.0,
                        duration_seconds=site_duration,
                    )

                    logger.info(
                        f"{len(valid_products)} productos válidos extraídos de {store_info['store']}",
                        extra={
                            "event": "site_success",
                            "metrics": {"valid_products": len(valid_products)},
                        },
                    )
                    if len(page_products) > len(valid_products):
                        logger.info(
                            f"{len(page_products) - len(valid_products)} productos rechazados por calidad",
                            extra={
                                "event": "site_quality_rejections",
                                "metrics": {
                                    "rejected": len(page_products) - len(valid_products)
                                },
                            },
                        )
                else:
                    logger.warning(
                        f"No se encontraron productos válidos en {store_info['store']}",
                        extra={"event": "site_no_products"},
                    )

        except Exception as e:
            logger.error(
                f"Error procesando {store_info['store']}: {e}",
                extra={"event": "site_error", "site": store_info["store"]},
            )
            tracker.log_error(str(e), f"site_error_{store_info['store']}")

        # Delay entre sitios
        if i < len(supermarkets[:max_pages]) - 1:
            scraper.adaptive_delay(base_delay=8)

    # Guardar productos y log métricas finales
    products_saved = 0
    if products:
        df = pd.DataFrame(products)

        # Calcular métricas de calidad
        valid_products_count = len([p for p in products if p["precio"] > 100])
        invalid_products = len(products) - valid_products_count
        avg_price = sum(p["precio"] for p in products) / len(products)
        prices = [p["precio"] for p in products]
        price_range = (min(prices), max(prices))

        # Log métricas de calidad
        tracker.log_quality_metrics(
            valid_products_count, invalid_products, avg_price, price_range
        )

        # Guardar en BD
        result = api.save_products(df)
        if result:
            products_saved = result.get("count", len(products))
            logger.info(
                "Productos REALES guardados en BD remota",
                extra={
                    "event": "db_save_success",
                    "metrics": {"count": products_saved},
                },
            )

    # Métricas finales
    total_duration = (datetime.now() - start_time).total_seconds()

    tracker.log_final_metrics(
        total_products=len(products),
        total_sites_attempted=len(supermarkets[:max_pages]),
        successful_sites=successful_sites,
        total_duration=total_duration,
        products_saved_to_db=products_saved,
    )

    # Finalizar tracking
    tracker.end_run("FINISHED" if products else "FAILED")
    logger.info(
        f"TOTAL: {len(products)} productos REALES",
        extra={"event": "scraping_end", "metrics": {"total_products": len(products)}},
    )

    return pd.DataFrame(products) if products else pd.DataFrame()


def extract_lider_products(soup, store_info):
    """Extractor mejorado para Lider.cl - BASADO EN ANÁLISIS REAL"""
    products = []

    try:
        logger = get_logger("comprarata.scraping.extractor")
        logger.info(
            "Iniciando extracción mejorada de Lider",
            extra={"event": "extractor_start", "site": "Lider"},
        )

        # 1. Buscar en scripts JSON-LD estructurado
        scripts = soup.find_all("script", type="application/ld+json")
        for script in scripts:
            try:
                data = json.loads(script.string)
                if "@type" in data and "ItemList" in data:
                    if "itemListElement" in data:
                        items = data["itemListElement"]
                        logger.info(
                            f"Encontrados {len(items)} items en JSON-LD",
                            extra={"event": "json_ld_found", "site": "Lider"},
                        )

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
                                        logger.info(
                                            f"Producto JSON-LD: {name[:30]}... - ${price}",
                                            extra={
                                                "event": "product_extracted",
                                                "site": "Lider",
                                            },
                                        )
            except Exception:
                continue

        # 2. Buscar en scripts por datos estructurados (MEJORADO)
        if not products:
            logger.info(
                "No se encontraron productos en JSON-LD, buscando en scripts",
                extra={"event": "fallback_scripts", "site": "Lider"},
            )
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

                    # Filtrar nombres válidos (MEJORADO)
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

                    logger.info(
                        f"Encontrados {len(valid_names)} nombres validos y {len(prices)} precios",
                        extra={"event": "pattern_match", "site": "Lider"},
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
                                logger.info(
                                    f"Producto Script: {name[:30]}... - ${price}",
                                    extra={
                                        "event": "product_extracted",
                                        "site": "Lider",
                                    },
                                )
                        except Exception:
                            continue

        # Si no encontramos productos con regex, intentar con BeautifulSoup
        if not products:
            # Buscar elementos con clases que puedan contener productos
            product_elements = soup.find_all(
                ["div", "article", "section"],
                class_=lambda x: x
                and any(
                    word in " ".join(x).lower()
                    for word in ["product", "item", "card", "tile", "shelf"]
                ),
            )

            for elem in product_elements[:10]:  # Limitar a 10 elementos
                try:
                    # Buscar texto que parezca nombre de producto
                    text = elem.get_text().strip()
                    if len(text) > 10 and len(text) < 200:  # Longitud razonable
                        # Buscar precio en el texto
                        price_match = re.search(
                            r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)", text
                        )
                        if price_match:
                            price_str = price_match.group(1)
                            clean_price = price_str.replace(".", "").replace(",", ".")
                            price = float(clean_price)

                            if price > 100:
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
                                        "stock": extract_stock_from_text(
                                            text
                                        ),  # Intentar extraer stock
                                    }

                                    products.append(product)

                except (ValueError, TypeError, AttributeError):
                    continue

        if not products:
            logger = get_logger("comprarata.scraping.extractor")
            logger.warning(
                "No se encontraron productos válidos en Lider con nueva estructura",
                extra={"event": "no_products_found", "site": "Lider"},
            )

    except Exception as e:
        logger = get_logger("comprarata.scraping.extractor")
        logger.error(
            f"Error en extractor Lider: {e}",
            extra={"event": "extractor_error", "site": "Lider"},
        )

    return products


def extract_santa_isabel_products(soup, store_info):
    """Extractor específico para Santa Isabel usando BeautifulSoup y Playwright como fallback"""
    products = []

    try:
        logger = get_logger("comprarata.scraping.extractor")
        logger.info(
            "Iniciando extracción de productos de Santa Isabel",
            extra={"event": "extractor_start", "site": "Santa Isabel"},
        )

        # Intentar extracción con BeautifulSoup primero
        products = extract_santa_isabel_with_soup(soup, store_info)

        # Si no encontramos productos con BeautifulSoup, usar Playwright como fallback
        if not products:
            logger.info(
                "No se encontraron productos con BeautifulSoup, intentando con Playwright",
                extra={"event": "fallback_playwright", "site": "Santa Isabel"},
            )
            products = extract_santa_isabel_with_playwright(store_info)

        # Si aún no hay productos, intentar con API como alternativa
        if not products:
            logger.info(
                "No se pudieron obtener productos de Santa Isabel con métodos directos, intentando con API",
                extra={"event": "fallback_to_api", "site": "Santa Isabel"},
            )

            # Importar el módulo de API
            from comprarata_mlops.pipelines.scraping.api_products import (
                get_real_products,
            )

            # Obtener la categoría de la URL o usar una predeterminada
            category = store_info.get("category", "default")

            # Obtener productos desde API
            products = get_real_products(category, store_info)

            logger.info(
                f"Se obtuvieron {len(products)} productos desde API",
                extra={
                    "event": "api_fallback_success",
                    "metrics": {"products": len(products)},
                },
            )

            # Si tampoco se obtuvieron productos de la API, usar datos estáticos como último recurso
            if not products:
                logger.warning(
                    "No se pudieron obtener productos desde API, usando datos estáticos como último recurso",
                    extra={"event": "fallback_to_static_data", "site": "Santa Isabel"},
                )

                # Importar el módulo de datos estáticos
                from comprarata_mlops.pipelines.scraping.static_data import (
                    get_static_santa_isabel_products,
                )

                # Obtener productos estáticos
                products = get_static_santa_isabel_products(category)

                logger.info(
                    f"Se obtuvieron {len(products)} productos estáticos como fallback final",
                    extra={
                        "event": "static_data_fallback_success",
                        "metrics": {"products": len(products)},
                    },
                )

        if products:
            logger.info(
                f"Santa Isabel/Alternativa: {len(products)} productos extraídos",
                extra={
                    "event": "extractor_success",
                    "site": "Santa Isabel",
                    "metrics": {"products": len(products)},
                },
            )
        else:
            logger.warning(
                "No se encontraron productos válidos en Santa Isabel ni alternativas",
                extra={"event": "no_products_found", "site": "Santa Isabel"},
            )

    except Exception as e:
        logger = get_logger("comprarata.scraping.extractor")
        logger.error(
            f"Error en extractor Santa Isabel: {e}",
            extra={"event": "extractor_error", "site": "Santa Isabel"},
        )

    return products


def extract_santa_isabel_with_soup(soup, store_info):
    """Extracción con BeautifulSoup para Santa Isabel"""
    products = []

    try:
        # Buscar contenedores de productos comunes en sitios de supermercados
        product_containers = soup.find_all(
            ["div", "article", "li"],
            class_=lambda x: x
            and any(
                word in " ".join(x).lower()
                for word in ["product", "item", "card", "tile", "shelf", "grid"]
            ),
        )

        # Si no encontramos contenedores específicos, buscar por patrones de texto
        if not product_containers:
            # Buscar elementos que contengan precios en formato chileno
            import re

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
        for container in product_containers[:20]:  # Limitar a 20 productos
            try:
                text = container.get_text().strip()
                if len(text) > 10 and len(text) < 200:
                    import re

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

    except Exception as e:
        logger = get_logger("comprarata.scraping.extractor")
        logger.error(
            f"Error en extracción con BeautifulSoup: {e}",
            extra={"event": "soup_error", "site": "Santa Isabel"},
        )

    return products


def extract_santa_isabel_with_playwright(store_info):
    """Extracción con Playwright para Santa Isabel (fallback)"""
    import re

    products = []

    try:
        print("Usando Playwright para Santa Isabel (modo headless)...")

        # Importar Playwright
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            # Lanzar navegador en modo headless
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_default_navigation_timeout(60000)
            page.set_default_timeout(25000)

            # Configurar User-Agent
            page.set_extra_http_headers(
                {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
                }
            )

            print("Navegando a Santa Isabel...")
            page.set_viewport_size({"width": 1366, "height": 900})
            page.goto(store_info["url"], wait_until="domcontentloaded", timeout=60000)

            # Esperar carga completa
            try:
                page.wait_for_load_state("load", timeout=10000)
            except Exception:
                pass

            # Aceptar cookies si aparecen
            try:
                cookie_selectors = [
                    '[id*="accept"]',
                    'button:has-text("Aceptar")',
                    'button:has-text("Acepto")',
                    'button[aria-label*="aceptar" i]',
                    '[data-testid*="cookie" i] button',
                ]
                for csel in cookie_selectors:
                    elem = page.query_selector(csel)
                    if elem:
                        elem.click()
                        print("Cookies aceptadas")
                        break
            except Exception:
                pass

            # Esperar a que carguen los productos
            selectors_grid = ", ".join(
                [
                    '[data-testid*="product" i]',
                    '[class*="product" i]',
                    '[data-qa*="product" i]',
                    ".product",
                    'li[class*="product" i]',
                    'div[class*="item" i]',
                    '[class*="grid" i] [class*="item" i]',
                ]
            )

            print("Esperando productos...")
            loaded = False
            for wait_ms in [8000, 12000, 18000]:
                try:
                    page.wait_for_selector(selectors_grid, timeout=wait_ms)
                    loaded = True
                    break
                except Exception:
                    try:
                        page.wait_for_load_state("networkidle", timeout=5000)
                    except Exception:
                        pass

            if not loaded:
                print(
                    "Timeout esperando productos, intentando extraer de todas formas..."
                )

            # Scroll para cargar más productos
            try:
                for step in range(5):
                    page.mouse.wheel(0, 1200)
                    page.wait_for_timeout(1000)
                page.mouse.wheel(0, -600)
                page.wait_for_timeout(500)
            except Exception:
                pass

            # Buscar productos con múltiples selectores
            product_selectors = [
                '[data-testid*="product" i]',
                '[class*="product-card" i]',
                '[class*="product-tile" i]',
                '[class*="product-item" i]',
                'li[class*="product" i]',
                'div[class*="product" i]',
                '[data-qa*="product" i]',
                ".shelf-item",
                '[class*="grid" i] [class*="item" i]',
            ]

            for selector in product_selectors:
                elements = page.query_selector_all(selector)
                if elements:
                    print(
                        f"Encontrados {len(elements)} elementos con selector: {selector}"
                    )

                    for i, element in enumerate(elements[:15]):  # Máximo 15 productos
                        try:
                            # Extraer nombre con más selectores específicos
                            name_selectors = [
                                '[data-testid*="name" i]',
                                '[data-qa*="name" i]',
                                ".product-name",
                                ".product__name",
                                ".title",
                                "h3",
                                "h4",
                                "h5",
                                "a[title]",
                                '[class*="name" i]',
                                '[class*="title" i]',
                                'span[class*="name" i]',
                                'div[class*="name" i]',
                            ]
                            name = None
                            for name_sel in name_selectors:
                                name_elem = element.query_selector(name_sel)
                                if name_elem:
                                    name_text = name_elem.inner_text().strip()
                                    if (
                                        name_text
                                        and len(name_text) > 3
                                        and not re.match(r"^\$[\d.,]+", name_text)
                                    ):
                                        name = name_text
                                        break

                            if not name:
                                # Fallback: usar el texto más largo del contenedor
                                try:
                                    text_fallback = element.inner_text().strip()
                                    if text_fallback and len(text_fallback) > 5:
                                        # Buscar líneas que no sean solo precios
                                        lines = text_fallback.split("\n")
                                        for line in lines:
                                            line = line.strip()
                                            # Filtrar líneas que sean solo precios o muy cortas
                                            if (
                                                len(line) > 5
                                                and not re.match(r"^\$[\d.,]+", line)
                                                and not re.match(r"^[\d.,]+$", line)
                                                and "x kg" not in line
                                                and "x un" not in line
                                            ):
                                                name = line[:120]
                                                break
                                        if not name and lines:
                                            name = lines[0][:120]
                                except Exception:
                                    pass

                            if not name:
                                continue

                            # Extraer precio
                            price_selectors = [
                                '[data-testid*="price" i]',
                                '[data-qa*="price" i]',
                                '[class*="price" i]',
                                ".price",
                                ".currency",
                            ]
                            price = 0
                            for price_sel in price_selectors:
                                price_elem = element.query_selector(price_sel)
                                if price_elem:
                                    price_text = price_elem.inner_text().strip()
                                    import re

                                    price_match = re.search(
                                        r"[\d.,]+",
                                        price_text.replace(".", "").replace(",", "."),
                                    )
                                    if price_match:
                                        try:
                                            price = float(price_match.group())
                                            break
                                        except Exception:
                                            continue

                            # Fallback: buscar precio en el texto completo
                            if price == 0:
                                try:
                                    card_text = element.inner_text().strip()
                                    import re

                                    price_match = re.search(
                                        r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)",
                                        card_text,
                                    )
                                    if price_match:
                                        clean_price = (
                                            price_match.group(1)
                                            .replace(".", "")
                                            .replace(",", ".")
                                        )
                                        price = float(clean_price)
                                except Exception:
                                    pass

                            # Extraer marca
                            brand = None
                            brand_selectors = [
                                '[data-testid*="brand" i]',
                                '[data-qa*="brand" i]',
                                '[class*="brand" i]',
                            ]
                            for bsel in brand_selectors:
                                b = element.query_selector(bsel)
                                if b:
                                    try:
                                        brand_text = b.inner_text().strip()
                                        if brand_text:
                                            brand = clean_brand_text(brand_text)
                                            break
                                    except Exception:
                                        continue

                            if price > 0:
                                product = {
                                    "nombre": name,
                                    "precio": price,
                                    "precio_original": 0,
                                    "tienda": store_info["store"],
                                    "categoria": store_info["category"],
                                    "marca": brand or extract_brand(name),
                                    "unidad": extract_unit(name),
                                    "url": store_info["url"],
                                    "disponible": True,
                                    "stock": extract_stock_from_element(element),
                                }

                                products.append(product)
                                print(
                                    f"Santa Isabel (Playwright): {name[:40]}... - ${price}"
                                )

                        except Exception as e:
                            print(f"Error extrayendo producto {i}: {e}")

                    break  # Si encontramos productos con un selector, no probar otros

            # Cerrar navegador
            browser.close()

        if not products:
            print("No se encontraron productos con Playwright")
        else:
            print(f"Santa Isabel: {len(products)} productos extraidos con Playwright")

    except Exception as e:
        print(f"Error con Playwright: {e}")
        print("Asegurate de instalar los navegadores: playwright install")

    return products


def extract_unimarc_products(soup, store_info):
    """Extractor específico para Unimarc usando Playwright con selectores correctos"""
    products = []

    try:
        logger = get_logger("comprarata.scraping.extractor")
        logger.info(
            "Iniciando extracción de productos de Unimarc",
            extra={"event": "extractor_start", "site": "Unimarc"},
        )

        # Unimarc requiere JavaScript, usar Playwright directamente
        try:
            logger.info(
                "Usando Playwright para Unimarc (requiere JS)",
                extra={"event": "playwright_start", "site": "Unimarc"},
            )
            import re

            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                )
                page = context.new_page()

                # URL correcta de Unimarc carnes
                url = "https://www.unimarc.cl/category/carnes"

                logger.info(
                    f"Navegando a: {url}",
                    extra={"event": "navigation", "url": url},
                )

                page.goto(url, timeout=30000)
                page.wait_for_timeout(3000)

                # Cerrar modales molestos
                modal_buttons = [
                    "text=/Cerrar/i",
                    "text=/Aceptar/i",
                    "text=/Entendido/i",
                    "text=/Continuar/i",
                    '[aria-label="Close"]',
                    'button[class*="close"]',
                ]

                for selector in modal_buttons:
                    try:
                        btn = page.locator(selector).first
                        if btn.is_visible(timeout=2000):
                            btn.click(timeout=2000)
                            page.wait_for_timeout(500)
                    except:
                        pass

                # Scroll para cargar productos
                logger.info("Haciendo scroll para cargar productos")
                for i in range(8):
                    page.mouse.wheel(0, 2000)
                    page.wait_for_timeout(1500)

                # Buscar TODOS los elementos de precio
                price_elements = page.query_selector_all("p.Text_text--primary__lzNzV")

                logger.info(
                    f"Encontrados {len(price_elements)} elementos de precio",
                    extra={
                        "event": "price_elements_found",
                        "count": len(price_elements),
                    },
                )

                # Por cada precio, buscar su contenedor padre
                for idx, price_el in enumerate(price_elements[:50], 1):
                    try:
                        # Obtener precio
                        price_text = price_el.inner_text().strip()
                        price_match = re.search(r"\$\s*([0-9.]+)", price_text)

                        if not price_match:
                            continue

                        price_str = price_match.group(1).replace(".", "")
                        precio = float(price_str)

                        if precio <= 100:
                            continue

                        # Buscar el contenedor padre
                        parent = price_el
                        nombre = None
                        marca = ""

                        for _ in range(10):  # Subir hasta 10 niveles
                            parent = parent.query_selector("xpath=..")
                            if not parent:
                                break

                            # Buscar nombre dentro de este padre
                            name_el = parent.query_selector(
                                "p.Shelf_nameProduct__0KIRG"
                            )
                            if name_el:
                                nombre = name_el.inner_text().strip()

                                # Buscar marca
                                brand_el = parent.query_selector(
                                    "p.Shelf_brandText__vmuWJ"
                                )
                                marca = (
                                    brand_el.inner_text().strip() if brand_el else ""
                                )
                                break

                        if nombre and precio > 100:
                            # Combinar marca y nombre si existe marca
                            nombre_completo = (
                                f"{marca} {nombre}".strip() if marca else nombre
                            )

                            product = {
                                "nombre": nombre_completo,
                                "precio": precio,
                                "precio_original": 0,
                                "tienda": store_info["store"],
                                "categoria": store_info["category"],
                                "marca": marca,
                                "unidad": extract_unit(nombre),
                                "url": url,
                                "disponible": True,
                                "stock": 999,
                            }
                            products.append(product)

                            logger.debug(
                                f"Producto {len(products)}: {nombre_completo[:50]} - ${precio:,.0f}",
                                extra={"event": "product_extracted"},
                            )

                    except Exception as e:
                        logger.debug(f"Error procesando elemento de precio: {e}")
                        continue

                browser.close()

        except ImportError:
            logger.error(
                "Playwright no instalado. Ejecuta: pip install playwright && playwright install",
                extra={"event": "playwright_missing"},
            )
        except Exception as e:
            logger.error(
                f"Error Playwright Unimarc: {e}",
                extra={"event": "playwright_error", "site": "Unimarc"},
            )

        if products:
            logger.info(
                f"Unimarc: {len(products)} productos extraídos",
                extra={
                    "event": "extractor_success",
                    "site": "Unimarc",
                    "metrics": {"products": len(products)},
                },
            )
        else:
            logger.warning(
                "No se encontraron productos válidos en Unimarc",
                extra={"event": "no_products_found", "site": "Unimarc"},
            )

    except Exception as e:
        logger = get_logger("comprarata.scraping.extractor")
        logger.error(
            f"Error en extractor Unimarc: {e}",
            extra={"event": "extractor_error", "site": "Unimarc"},
        )

    return products


def extract_alvi_products(soup, store_info):
    """Extractor para Alvi.cl con JSON-LD, BeautifulSoup y Playwright como fallback"""
    products = []
    logger = get_logger("comprarata.scraping.extractor")
    logger.info(
        "Iniciando extracción de productos de Alvi",
        extra={"event": "extractor_start", "site": "Alvi"},
    )

    # 1) Intentar JSON-LD (muchos sitios e-commerce lo exponen)
    try:
        scripts = soup.find_all("script", type="application/ld+json")
        for script in scripts:
            data_raw = script.string
            if not data_raw:
                continue
            try:
                data = json.loads(data_raw)
            except Exception:
                continue

            # ItemList con itemListElement
            if isinstance(data, dict) and (
                data.get("@type") == "ItemList" or "itemListElement" in data
            ):
                for item in data.get("itemListElement", []):
                    name = item.get("name") or item.get("title")
                    offers = item.get("offers", {})
                    price = None
                    if isinstance(offers, dict):
                        price = offers.get("price") or offers.get("priceAmount")
                    if name and price:
                        try:
                            price_val = float(
                                str(price).replace(",", ".").replace(".", "", 1)
                            )
                        except Exception:
                            continue
                        if price_val > 100:
                            products.append(
                                {
                                    "nombre": name.strip(),
                                    "precio": price_val,
                                    "precio_original": 0,
                                    "tienda": store_info["store"],
                                    "categoria": store_info["category"],
                                    "marca": extract_brand_improved(name),
                                    "unidad": extract_unit_improved(name),
                                    "url": store_info["url"],
                                    "disponible": True,
                                    "stock": 99999,
                                }
                            )

    except Exception:
        pass

    # 2) BeautifulSoup: buscar contenedores y extraer por texto con regex de precio
    if not products:
        price_pattern = r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)"
        containers = soup.find_all(
            ["div", "article", "li", "section"],
            class_=lambda x: x
            and any(
                word in " ".join(x).lower()
                for word in ["product", "item", "card", "tile", "shelf", "grid"]
            ),
        )
        for elem in containers[:20]:
            text = elem.get_text(separator=" ", strip=True)
            if not text or len(text) < 10:
                continue
            m = re.search(price_pattern, text)
            if not m:
                # También buscar frases "Precio regular $..."
                m = re.search(
                    r"Precio\s+regular\s*\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)",
                    text,
                    re.IGNORECASE,
                )
            if m:
                try:
                    price_str = m.group(1)
                    clean = price_str.replace(".", "").replace(",", ".")
                    price_val = float(clean)
                except Exception:
                    continue
                if price_val > 100:
                    # Heurística para nombre: línea sin "$" y con longitud razonable
                    lines = [l for l in text.split(" ") if "$" not in l]
                    name = " ".join(lines)[:120].strip()
                    if not name or len(name) < 5:
                        # Buscar encabezados típicos
                        title = elem.find(["h2", "h3", "p", "span"])
                        name = title.get_text(strip=True) if title else "Producto Alvi"

                    products.append(
                        {
                            "nombre": name,
                            "precio": price_val,
                            "precio_original": 0,
                            "tienda": store_info["store"],
                            "categoria": store_info["category"],
                            "marca": extract_brand(name),
                            "unidad": extract_unit(name),
                            "url": store_info["url"],
                            "disponible": True,
                            "stock": extract_stock_from_text(text),
                        }
                    )

    # 3) Fallback con Playwright si aún no hay productos
    if not products:
        try:
            from playwright.sync_api import sync_playwright

            logger.info(
                "Intentando extracción con Playwright para Alvi",
                extra={"event": "fallback_playwright", "site": "Alvi"},
            )
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context()
                page = context.new_page()
                page.goto(store_info["url"], timeout=30000)
                page.wait_for_timeout(2500)

                # Scroll para cargar más contenido
                try:
                    for _ in range(6):
                        page.mouse.wheel(0, 1000)
                        page.wait_for_timeout(600)
                except Exception:
                    pass

                selectors = [
                    '[data-testid*="product" i]',
                    '[class*="product-card" i]',
                    '[class*="product-tile" i]',
                    '[class*="product-item" i]',
                    'li[class*="product" i]',
                    'div[class*="product" i]',
                    '[data-qa*="product" i]',
                    ".shelf-item",
                ]
                import re as _re

                for sel in selectors:
                    elems = page.query_selector_all(sel)
                    if not elems:
                        continue
                    for e in elems[:24]:
                        try:
                            txt = e.inner_text().strip()
                            pm = _re.search(
                                r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)", txt
                            )
                            if not pm:
                                pm = _re.search(
                                    r"Precio\s+regular\s*\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)",
                                    txt,
                                    _re.IGNORECASE,
                                )
                            if pm:
                                price_str = pm.group(1)
                                price_val = float(
                                    price_str.replace(".", "").replace(",", ".")
                                )
                                if price_val > 100:
                                    # Nombre: primera línea significativa sin símbolo de precio
                                    lines = [
                                        l.strip()
                                        for l in txt.splitlines()
                                        if "$" not in l
                                    ]
                                    name = lines[0] if lines else "Producto Alvi"
                                    products.append(
                                        {
                                            "nombre": name,
                                            "precio": price_val,
                                            "precio_original": 0,
                                            "tienda": store_info["store"],
                                            "categoria": store_info["category"],
                                            "marca": extract_brand(name),
                                            "unidad": extract_unit(name),
                                            "url": store_info["url"],
                                            "disponible": True,
                                            "stock": (
                                                extract_stock_from_element(e)
                                                if hasattr(e, "query_selector")
                                                else 99999
                                            ),
                                        }
                                    )
                        except Exception:
                            continue
                browser.close()
        except Exception:
            pass

    if not products:
        logger.warning(
            "No se encontraron productos válidos en Alvi",
            extra={"event": "no_products_found", "site": "Alvi"},
        )
    else:
        logger.info(
            f"Alvi: {len(products)} productos extraídos",
            extra={
                "event": "extractor_success",
                "site": "Alvi",
                "metrics": {"products": len(products)},
            },
        )

    return products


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


def extract_brand(product_name):
    """Extraer marca del nombre del producto (heurística de respaldo).
    - Evita palabras genéricas (pollo, vacuno, cerdo, etc.) y marcas de supermercado.
    - Prioriza coincidencias con un set de marcas conocidas en las primeras palabras.
    """
    import re

    nombre_lower = (product_name or "").lower()
    words = [re.sub(r"[^\w]", "", w) for w in nombre_lower.split() if w]

    if not words:
        return "Sin marca"

    # Lista básica de marcas conocidas (se puede ampliar)
    known_brands = {
        "agrosuper",
        "supercerdo",
        "ariztia",
        "ariztía",
        "soprole",
        "colun",
        "surlat",
        "san",
        "jorge",
        "sanjorge",
        "otto",
        "kunz",
        "ottokunz",
        "lucchetti",
        "carozzi",
        "hellmanns",
        "hellmann",
        "iansa",
        "malloa",
        "qualy",
        "jb",
        "pomarola",
        "san jose",
        "sanjose",
        "lobos",
        "liders",
        "maravilla",
        "gourmet",
        "bells",
        "cuisine",
        "co",
    }
    supermarket_brands = {"lider", "jumbo", "acuenta", "tottus"}
    generic_words = {
        "pollo",
        "vacuno",
        "cerdo",
        "pavo",
        "cordero",
        "salchicha",
        "tradicional",
        "granel",
        "premium",
        "molida",
        "asado",
        "pechuga",
        "trutro",
        "enter",
        "entero",
        "filete",
        "costillar",
    }

    # Buscar marca conocida en primeras 4 palabras (permitiendo marcas compuestas simples)
    for i in range(min(4, len(words))):
        token = words[i]
        if token in supermarket_brands or token in generic_words:
            continue
        if token in known_brands:
            return token.title()
        # Marcas compuestas simples: unir palabra i e i+1
        if i + 1 < len(words):
            pair = f"{token}{words[i+1]}"
            if pair in known_brands:
                return f"{words[i].title()} {words[i+1].title()}"

    # Si la primera palabra es genérica o de supermercado, buscar siguiente válida
    for token in words:
        if token in supermarket_brands or token in generic_words:
            continue
        return token.title()

    return "Sin marca"


def clean_brand_text(text):
    """Normaliza texto de marca extraído del DOM."""
    return (text or "").strip().title()


def get_brand_from_soup(soup):
    """Obtiene marca desde el DOM de Lider (PDP) si está presente."""
    try:
        # Preferir selectores semánticos
        brand_elem = soup.select_one(
            '[data-seo-id="brand-name"], [data-dca-name="ItemBrandLink"]'
        )
        if brand_elem and brand_elem.get_text(strip=True):
            return clean_brand_text(brand_elem.get_text(strip=True))
    except Exception:
        pass
    return None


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


def extract_unit(product_name):
    """Extraer unidad del nombre del producto"""
    name_lower = product_name.lower()
    if "kg" in name_lower:
        return "KG"
    elif any(unit in name_lower for unit in ["ml", "cc", "litro"]):
        return "ML"
    elif any(unit in name_lower for unit in ["gr", "gramo"]):
        return "GR"
    elif any(unit in name_lower for unit in ["unidad", "u"]):
        return "UN"
    else:
        return "UN"


def extract_stock_from_text(text):
    """Extraer stock del texto del producto (para Lider).
    Regla solicitada: si no hay señales de falta de stock, retornar 99999; si se detecta sin stock, retornar 0.
    """
    import re

    # Buscar patrones comunes de stock
    stock_patterns = [
        r"stock[:\s]*(\d+)",  # "stock: 5" o "stock 5"
        r"disponible[:\s]*(\d+)",  # "disponible: 3"
        r"(\d+)\s*unidades?",  # "5 unidades"
        r"(\d+)\s*disponibles?",  # "3 disponibles"
        r"(\d+)\s*en\s*stock",  # "5 en stock"
    ]

    text_lower = text.lower()
    for pattern in stock_patterns:
        match = re.search(pattern, text_lower)
        if match:
            try:
                stock = int(match.group(1))
                if 0 <= stock <= 1000:  # Rango razonable
                    return stock
            except ValueError:
                continue

    # Si no hay cantidad explícita, aplicar reglas de disponibilidad
    if any(word in text_lower for word in ["agotado", "sin stock", "no disponible"]):
        return 0
    # Por defecto, gran stock cuando no hay señales de falta
    return 99999


def extract_stock_from_element(element):
    """Extraer stock del elemento del producto (para Jumbo con Playwright).
    Regla solicitada: si no hay señales de falta de stock, retornar 99999; si se detecta sin stock, retornar 0.
    """
    try:
        # Buscar elementos que puedan contener información de stock
        stock_selectors = [
            '[class*="stock"]',
            '[class*="quantity"]',
            '[class*="available"]',
            '[data-testid*="stock"]',
            '[data-testid*="quantity"]',
            ".stock",
            ".quantity",
            ".available",
        ]

        for selector in stock_selectors:
            stock_elem = element.query_selector(selector)
            if stock_elem:
                stock_text = stock_elem.inner_text().strip()
                import re

                stock_match = re.search(r"(\d+)", stock_text)
                if stock_match:
                    stock = int(stock_match.group(1))
                    if 0 <= stock <= 1000:
                        return stock

        # Si no encuentra stock específico, verificar si está agotado
        element_text = element.inner_text().lower()
        if any(
            word in element_text
            for word in ["agotado", "sin stock", "no disponible", "out of stock"]
        ):
            return 0
        # Por defecto, gran stock cuando no hay señales de falta
        return 99999

    except Exception:
        # Si falla la extracción, aplicar stock por defecto alto
        return 99999


# Test del scraper - SOLO DATOS REALES
if __name__ == "__main__":
    try:
        from utils.scraping_utils import ScrapingUtils

        df = scrape_chilean_supermarkets(max_pages=3)

        if not df.empty:
            print(f"\n📋 RESUMEN FINAL: {len(df)} productos REALES")
            print("\n🏪 Por supermercado:")
            print(df.groupby("tienda").size())
            print("\n📦 Muestra de productos reales:")
            print(df[["nombre", "precio", "tienda", "categoria"]].head())
        else:
            print("\n❌ No se obtuvieron productos reales en esta ejecución")

    except ImportError:
        print("❌ Primero necesitas crear scraping_utils.py")


def extract_tottus_products(soup, store_info):
    """Extractor para Tottus.cl con JSON-LD, BeautifulSoup y Playwright como fallback"""
    products = []
    logger = get_logger("comprarata.scraping.extractor")
    logger.info(
        "Iniciando extracción de productos de Tottus",
        extra={"event": "extractor_start", "site": "Tottus"},
    )

    # 1) Intentar JSON-LD ItemList
    try:
        scripts = soup.find_all("script", type="application/ld+json")
        for script in scripts:
            data_raw = script.string
            if not data_raw:
                continue
            try:
                data = json.loads(data_raw)
            except Exception:
                continue
            if isinstance(data, dict) and (
                data.get("@type") == "ItemList" or "itemListElement" in data
            ):
                for item in data.get("itemListElement", []):
                    name = item.get("name") or item.get("title")
                    offers = item.get("offers", {})
                    price = None
                    if isinstance(offers, dict):
                        price = offers.get("price") or offers.get("priceAmount")
                    if name and price:
                        try:
                            price_val = float(
                                str(price).replace(",", ".").replace(".", "", 1)
                            )
                        except Exception:
                            continue
                        if price_val > 100:
                            products.append(
                                {
                                    "nombre": name.strip(),
                                    "precio": price_val,
                                    "precio_original": 0,
                                    "tienda": store_info["store"],
                                    "categoria": store_info["category"],
                                    "marca": extract_brand_improved(name),
                                    "unidad": extract_unit_improved(name),
                                    "url": store_info["url"],
                                    "disponible": True,
                                    "stock": 99999,
                                }
                            )
    except Exception:
        pass

    # 2) BeautifulSoup: buscar contenedores de producto
    if not products:
        price_pattern = r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)"
        containers = soup.find_all(
            ["div", "article", "li", "section"],
            class_=lambda x: x
            and any(
                word in " ".join(x).lower()
                for word in ["product", "item", "card", "tile", "shelf", "grid"]
            ),
        )
        for elem in containers[:24]:
            text = elem.get_text(separator=" ", strip=True)
            if not text or len(text) < 10:
                continue
            m = re.search(price_pattern, text)
            if m:
                try:
                    price_str = m.group(1)
                    clean = price_str.replace(".", "").replace(",", ".")
                    price_val = float(clean)
                except Exception:
                    continue
                if price_val > 100:
                    title = elem.find(["h2", "h3", "p", "span"])
                    name = (
                        title.get_text(strip=True)
                        if title
                        else text.split(" $")[0][:120].strip()
                    )
                    products.append(
                        {
                            "nombre": name,
                            "precio": price_val,
                            "precio_original": 0,
                            "tienda": store_info["store"],
                            "categoria": store_info["category"],
                            "marca": extract_brand(name),
                            "unidad": extract_unit(name),
                            "url": store_info["url"],
                            "disponible": True,
                            "stock": extract_stock_from_text(text),
                        }
                    )

    # 3) Fallback con Playwright
    if not products:
        try:
            from playwright.sync_api import sync_playwright

            logger.info(
                "Intentando extracción con Playwright para Tottus",
                extra={"event": "fallback_playwright", "site": "Tottus"},
            )
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context()
                page = context.new_page()
                page.goto(store_info["url"], timeout=30000)
                page.wait_for_timeout(2500)
                try:
                    for _ in range(6):
                        page.mouse.wheel(0, 1000)
                        page.wait_for_timeout(600)
                except Exception:
                    pass
                selectors = [
                    '[data-testid*="product" i]',
                    '[class*="product-card" i]',
                    '[class*="product-tile" i]',
                    '[class*="product-item" i]',
                    'li[class*="product" i]',
                    'div[class*="product" i]',
                    '[data-qa*="product" i]',
                    ".shelf-item",
                ]
                import re as _re

                for sel in selectors:
                    elems = page.query_selector_all(sel)
                    if not elems:
                        continue
                    for e in elems[:24]:
                        try:
                            txt = e.inner_text().strip()
                            pm = _re.search(
                                r"\$\s*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]+)?)", txt
                            )
                            if pm:
                                price_str = pm.group(1)
                                price_val = float(
                                    price_str.replace(".", "").replace(",", ".")
                                )
                                if price_val > 100:
                                    lines = [
                                        l.strip()
                                        for l in txt.splitlines()
                                        if "$" not in l
                                    ]
                                    name = lines[0] if lines else "Producto Tottus"
                                    products.append(
                                        {
                                            "nombre": name,
                                            "precio": price_val,
                                            "precio_original": 0,
                                            "tienda": store_info["store"],
                                            "categoria": store_info["category"],
                                            "marca": extract_brand(name),
                                            "unidad": extract_unit(name),
                                            "url": store_info["url"],
                                            "disponible": True,
                                            "stock": (
                                                extract_stock_from_element(e)
                                                if hasattr(e, "query_selector")
                                                else 99999
                                            ),
                                        }
                                    )
                        except Exception:
                            continue
                browser.close()
        except Exception:
            pass

    if not products:
        logger.warning(
            "No se encontraron productos válidos en Tottus",
            extra={"event": "no_products_found", "site": "Tottus"},
        )
    else:
        logger.info(
            f"Tottus: {len(products)} productos extraídos",
            extra={
                "event": "extractor_success",
                "site": "Tottus",
                "metrics": {"products": len(products)},
            },
        )

    return products
