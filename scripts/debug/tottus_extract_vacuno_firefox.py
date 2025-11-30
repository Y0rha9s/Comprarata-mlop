#!/usr/bin/env python3
"""
Extracción de productos Tottus (categoría Vacuno) usando Firefox con Playwright.

Flujo:
- Abrir Firefox en modo visible con un contexto nuevo.
- Pausar para aceptar cookies y seleccionar comuna/tienda manualmente.
- Forzar navegación a la URL de Vacuno y, si redirige al inicio, intentar por el menú.
- Extraer nombre y precio de los primeros 50 productos.
- Guardar JSON y una captura de pantalla.
"""

import json
import re
from typing import Dict, List

from playwright.sync_api import sync_playwright

URL_HOME = "https://www.tottus.cl/tottus-cl"
URL_VACUNO = "https://www.tottus.cl/tottus-cl/lista/CATG27090/Vacuno"
OUTPUT_JSON = "tottus_vacuno_products_firefox.json"
OUTPUT_PNG = "tottus_vacuno_firefox.png"
UA_FIREFOX = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:131.0) "
    "Gecko/20100101 Firefox/131.0"
)


def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def parse_price(text: str) -> int:
    m = re.search(r"([\d\.]+)", text or "")
    if not m:
        return 0
    try:
        return int(m.group(1).replace(".", ""))
    except Exception:
        return 0


def extract_from_card(card) -> Dict:
    name_selectors = [
        "[data-testid*='product-name' i]",
        "[class*='name' i]",
        "h3",
        "h2",
        "[class*='title' i]",
    ]
    price_selectors = [
        "[data-testid*='price' i]",
        "[class*='price' i]",
        "span:has-text('$')",
    ]

    name = ""
    for sel in name_selectors:
        try:
            el = card.query_selector(sel)
            if el:
                name = clean_text(el.inner_text())
                if name:
                    break
        except Exception:
            pass

    price = 0
    for sel in price_selectors:
        try:
            el = card.query_selector(sel)
            if el:
                price = parse_price(clean_text(el.inner_text()))
                if price:
                    break
        except Exception:
            pass

    return {"name": name, "price": price}


def unique_products(products: List[Dict]) -> List[Dict]:
    seen = set()
    out = []
    for p in products:
        key = (p.get("name", ""), p.get("price", 0))
        if p.get("name") and key not in seen:
            seen.add(key)
            out.append(p)
    return out


def dismiss_overlays(page) -> None:
    selectors = [
        "button:has-text('Aceptar')",
        "button:has-text('Acepto')",
        "button:has-text('Entendido')",
        "button:has-text('Cerrar')",
        "[aria-label*='cerrar' i]",
        "button[aria-label*='close' i]",
        "[class*='close' i]",
    ]
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if loc.is_visible():
                loc.click()
                page.wait_for_timeout(500)
        except Exception:
            pass


def ensure_vacuno_url(page, url: str) -> None:
    try:
        page.goto(url, wait_until="networkidle")
    except Exception:
        pass
    page.wait_for_timeout(1500)
    try:
        page.wait_for_url("**CATG27090**", timeout=15000)
    except Exception:
        pass


def navigate_via_menu(page) -> None:
    candidates_menu = [
        "button:has-text('Categorías')",
        "[aria-label*='categor']",
        "text=CATEGORÍAS",
    ]
    for sel in candidates_menu:
        try:
            loc = page.locator(sel).first
            if loc.is_visible():
                loc.click()
                page.wait_for_timeout(800)
                break
        except Exception:
            pass

    candidates_carnes = [
        "a:has-text('Carnes y Pescados')",
        "a:has-text('Carnes')",
        "text=Carnes y Pescados",
    ]
    for sel in candidates_carnes:
        try:
            loc = page.locator(sel).first
            if loc.is_visible():
                loc.click()
                page.wait_for_timeout(800)
                break
        except Exception:
            pass

    candidates_vacuno = [
        "a[href*='CATG27090']",
        "a:has-text('Vacuno')",
        "text=Vacuno",
    ]
    for sel in candidates_vacuno:
        try:
            loc = page.locator(sel).first
            if loc.is_visible():
                loc.click()
                try:
                    page.wait_for_url("**CATG27090**", timeout=20000)
                except Exception:
                    pass
                break
        except Exception:
            pass


def pause_for_manual(page) -> None:
    print("Pausa breve: acepta cookies y selecciona comuna/tienda.")
    print("Esperando 20 segundos antes de continuar automáticamente...")
    try:
        page.wait_for_timeout(20000)
    except Exception:
        pass


def main(limit: int = 50):
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=False, slow_mo=120)
        context = browser.new_context(
            user_agent=UA_FIREFOX,
            service_workers="block",
            ignore_https_errors=True,
            locale="es-CL",
        )

        # Cerrar cualquier página por defecto
        try:
            for pg in context.pages:
                try:
                    pg.close()
                except Exception:
                    pass
        except Exception:
            pass

        page = context.new_page()
        page.set_default_timeout(60000)
        page.set_default_navigation_timeout(60000)

        # Ir al home primero para que puedas configurar comuna
        try:
            page.goto(URL_HOME, wait_until="domcontentloaded")
        except Exception:
            pass
        page.wait_for_timeout(1500)
        dismiss_overlays(page)
        pause_for_manual(page)

        # Intentar ir directo a Vacuno, si no, por menú
        ensure_vacuno_url(page, URL_VACUNO)
        if "CATG27090" not in page.url:
            navigate_via_menu(page)

        try:
            print(f"URL actual: {page.url}")
        except Exception:
            pass

        # Esperar contenedores de productos
        try:
            page.wait_for_selector(
                "[data-testid*='product' i], [class*='product-card' i], [class*='product-item' i], li[class*='product' i], div[class*='product' i]",
                timeout=20000,
            )
        except Exception:
            pass

        # Scroll para cargar más
        for _ in range(25):
            try:
                page.mouse.wheel(0, 1400)
                page.wait_for_timeout(250)
            except Exception:
                break

        # Seleccionar cards y extraer
        card_selectors = [
            "[data-testid*='product' i]",
            "[class*='product-card' i]",
            "[class*='product-item' i]",
            "li[class*='product' i]",
            "div[class*='product' i]",
            "article[class*='product' i]",
        ]

        cards = []
        for sel in card_selectors:
            try:
                elems = page.query_selector_all(sel)
                if elems:
                    cards.extend(elems)
            except Exception:
                pass

        products = []
        for card in cards:
            data = extract_from_card(card)
            if data.get("name"):
                products.append(data)
            if len(products) >= limit:
                break

        products = unique_products(products)
        print(
            f"Extraídos {len(products)} productos (únicos). Guardando {OUTPUT_JSON}..."
        )
        with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
            json.dump(products, f, ensure_ascii=False, indent=2)
        print(f"Archivo guardado: {OUTPUT_JSON}")

        try:
            page.screenshot(path=OUTPUT_PNG, full_page=True)
            print(f"Captura guardada: {OUTPUT_PNG}")
        except Exception:
            pass

        try:
            context.close()
        except Exception:
            pass
        try:
            browser.close()
        except Exception:
            pass


if __name__ == "__main__":
    main(50)
