#!/usr/bin/env python3
"""
Extrae productos de la categoría Vacuno de Tottus usando el perfil
persistente real de Edge/Chrome para reutilizar cookies y selección.

Limita el volumen (30–50 productos) y guarda un JSON con nombre y precio.
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, List

from playwright.sync_api import sync_playwright

URL = "https://www.tottus.cl/tottus-cl/lista/CATG27090/Vacuno"
OUTPUT_JSON = "tottus_vacuno_products.json"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0"
)


def get_profile_paths():
    local = os.environ.get("LOCALAPPDATA", str(Path.home()))
    edge_profile = Path(local) / "Microsoft" / "Edge" / "User Data"
    chrome_profile = Path(local) / "Google" / "Chrome" / "User Data"
    return edge_profile, chrome_profile


def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def dismiss_overlays(page) -> None:
    # Cierra banners de cookies, popups y overlays comunes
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
    # Fuerza la navegación a la URL de Vacuno y valida
    try:
        page.goto(url, wait_until="networkidle")
    except Exception:
        pass
    page.wait_for_timeout(1500)

    # Si no estamos en la URL deseada, reintentar con location.assign
    attempts = 0
    while ("CATG27090" not in page.url) and attempts < 3:
        try:
            page.evaluate(f"window.location.assign('{url}')")
        except Exception:
            pass
        page.wait_for_timeout(2000)
        attempts += 1

    try:
        page.wait_for_url("**CATG27090**", timeout=30000)
    except Exception:
        # Como fallback, intentar click en enlace de categoría si existe
        try:
            link = page.locator("a[href*='CATG27090']").first
            if link.is_visible():
                link.click()
                page.wait_for_url("**CATG27090**", timeout=30000)
        except Exception:
            pass


def open_incognito_with_cookies(p, cookies: List[Dict], url: str):
    # Abre un contexto no persistente bloqueando service workers y replica cookies
    try:
        browser = p.chromium.launch(
            headless=False, args=["--disable-blink-features=AutomationControlled"]
        )
        context = browser.new_context(
            service_workers="block", user_agent=UA, ignore_https_errors=True
        )
        cookies_tottus = [c for c in cookies if "tottus.cl" in c.get("domain", "")]
        if cookies_tottus:
            context.add_cookies(cookies_tottus)
        page = context.new_page()
        page.set_default_timeout(60000)
        page.set_default_navigation_timeout(60000)
        try:
            page.goto(url, wait_until="networkidle")
        except Exception:
            pass
        return browser, context, page
    except Exception:
        return None, None, None


def navigate_via_menu(page) -> None:
    # Intenta abrir la categoría a través del menú de la página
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


def parse_price(text: str) -> int:
    # Extrae dígitos de precios tipo "$ 5.990" → 5990
    m = re.search(r"([\d\.]+)", text)
    if not m:
        return 0
    val = m.group(1).replace(".", "")
    try:
        return int(val)
    except Exception:
        return 0


def extract_from_card(card) -> Dict:
    # Intenta múltiples selectores para nombre y precio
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
                txt = clean_text(el.inner_text())
                price = parse_price(txt)
                if price:
                    break
        except Exception:
            pass

    return {"name": name, "price": price}


def unique_products(products: List[Dict]) -> List[Dict]:
    seen = set()
    unique = []
    for p in products:
        key = (p.get("name", ""), p.get("price", 0))
        if key not in seen and p.get("name"):
            seen.add(key)
            unique.append(p)
    return unique


def main(limit: int = 50):
    edge_profile, chrome_profile = get_profile_paths()
    channels_try = []
    if edge_profile.exists():
        channels_try.append(("msedge", edge_profile))
    if chrome_profile.exists():
        channels_try.append(("chrome", chrome_profile))
    channels_try.append(
        (None, edge_profile if edge_profile.exists() else chrome_profile)
    )

    with sync_playwright() as p:
        context = None
        browser = None
        for channel, user_data_dir in channels_try:
            try:
                kwargs = {
                    "user_data_dir": str(user_data_dir),
                    "headless": False,
                    "slow_mo": 120,
                    "service_workers": "block",
                    "ignore_https_errors": True,
                    "user_agent": UA,
                }
                if channel:
                    kwargs["channel"] = channel
                context = p.chromium.launch_persistent_context(**kwargs)
                browser = context.browser
                break
            except Exception:
                continue

        if not context:
            print(
                "No se pudo iniciar el contexto persistente. Cierra el navegador y reintenta."
            )
            return

        # Cerrar pestañas iniciales del contexto persistente para evitar páginas por defecto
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

        # Forzar navegación a la URL deseada
        ensure_vacuno_url(page, URL)
        page.wait_for_timeout(2000)
        try:
            print(f"URL actual: {page.url}")
        except Exception:
            pass

        current_page = page
        inc_browser = None
        inc_context = None
        # Si seguimos fuera de la categoría, replicar cookies en un contexto limpio
        try:
            if "CATG27090" not in current_page.url:
                cookies = context.cookies()
                inc_browser, inc_context, inc_page = open_incognito_with_cookies(
                    p, cookies, URL
                )
                if inc_page:
                    current_page = inc_page
                    print(f"URL post-incognito: {current_page.url}")
            # Si aún no estamos en Vacuno, intentar vía menú
            if "CATG27090" not in current_page.url:
                navigate_via_menu(current_page)
                try:
                    print(f"URL tras menú: {current_page.url}")
                except Exception:
                    pass
        except Exception:
            pass

        try:
            if page.is_visible("text=Verificar que usted es un ser humano"):
                print("Verificación de seguridad detectada; esperando 10s...")
                page.wait_for_timeout(10000)
        except Exception:
            pass

        # Intentar cerrar banners/overlays
        dismiss_overlays(current_page)

        # Esperar a que aparezcan contenedores de productos
        try:
            current_page.wait_for_selector(
                "[data-testid*='product' i], [class*='product-card' i], [class*='product-item' i], li[class*='product' i], div[class*='product' i]",
                timeout=20000,
            )
        except Exception:
            pass

        # Scroll para cargar más contenido
        for _ in range(25):
            try:
                if hasattr(current_page, "mouse"):
                    current_page.mouse.wheel(0, 1400)
                current_page.wait_for_timeout(250)
            except Exception:
                break

        # Selecciona los contenedores de cards
        card_selectors = [
            "[data-testid*='product' i]",
            "[class*='product-card' i]",
            "[class*='product-item' i]",
            "li[class*='product' i]",
            "div[class*='product' i]",
            "article[class*='product' i]",
            "[class*='card' i][class*='product' i]",
        ]
        cards = []
        for sel in card_selectors:
            try:
                elems = current_page.query_selector_all(sel)
                if elems:
                    cards.extend(elems)
            except Exception:
                pass

        # Extrae y limita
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

        # Guardar captura de pantalla de contexto actual
        try:
            page.screenshot(path="tottus_vacuno_current.png", full_page=True)
            print("Captura guardada: tottus_vacuno_current.png")
        except Exception:
            pass

        # Intentar cerrar recursos
        for obj in [current_page, page]:
            try:
                if obj and hasattr(obj, "is_closed") and not obj.is_closed():
                    obj.close()
            except Exception:
                pass
        for ctx in [inc_context, context]:
            try:
                if ctx:
                    ctx.close()
            except Exception:
                pass
        for br in [inc_browser, browser]:
            try:
                if br:
                    br.close()
            except Exception:
                pass


if __name__ == "__main__":
    main(50)
