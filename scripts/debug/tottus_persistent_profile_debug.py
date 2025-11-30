#!/usr/bin/env python3
"""
Debug de Tottus usando el perfil persistente real de Edge/Chrome.

Reutiliza tus cookies y selección guardada (comuna/tienda).
IMPORTANTE: Cierra todas las ventanas de Edge/Chrome antes de ejecutar,
para evitar el bloqueo del directorio de perfil.
"""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://www.tottus.cl/tottus-cl/lista/CATG27090/Vacuno"
SCREENSHOT = "tottus_vacuno_persistent.png"


def count_product_like_elements(page):
    selectors = [
        '[data-testid*="product" i]',
        '[class*="product-card" i]',
        '[class*="product-tile" i]',
        '[class*="product-item" i]',
        'li[class*="product" i]',
        'div[class*="product" i]',
        ".shelf-item",
        '[data-qa*="product" i]',
    ]
    total = 0
    for sel in selectors:
        try:
            elems = page.query_selector_all(sel)
            count = len(elems)
            if count:
                print(f"Selector {sel} → {count}")
                total += count
        except Exception:
            pass
    return total


def get_profile_paths():
    local = os.environ.get("LOCALAPPDATA", str(Path.home()))
    edge_profile = Path(local) / "Microsoft" / "Edge" / "User Data"
    chrome_profile = Path(local) / "Google" / "Chrome" / "User Data"
    return edge_profile, chrome_profile


def main():
    edge_profile, chrome_profile = get_profile_paths()
    channels_try = []
    if edge_profile.exists():
        channels_try.append(("msedge", edge_profile))
    if chrome_profile.exists():
        channels_try.append(("chrome", chrome_profile))
    # Fallback: sin canal, usando Chromium con un dir temporal (no reutiliza cookies)
    channels_try.append(
        (None, edge_profile if edge_profile.exists() else chrome_profile)
    )

    with sync_playwright() as p:
        context = None
        browser = None
        last_error = None
        for channel, user_data_dir in channels_try:
            try:
                kwargs = {
                    "user_data_dir": str(user_data_dir),
                    "headless": False,
                    "slow_mo": 150,
                }
                if channel:
                    kwargs["channel"] = channel
                context = p.chromium.launch_persistent_context(**kwargs)
                browser = context.browser
                print(f"Lanzado con canal={channel} y perfil={user_data_dir}")
                break
            except Exception as e:
                last_error = e
                print(f"Fallo lanzando canal={channel} con perfil={user_data_dir}: {e}")

        if not context:
            print(
                "No se pudo iniciar un contexto persistente. Cierra el navegador y reintenta."
            )
            if last_error:
                print(f"Último error: {last_error}")
            return

        page = context.new_page()
        page.set_default_timeout(60000)
        page.set_default_navigation_timeout(60000)
        page.goto(URL)
        page.wait_for_timeout(3000)

        try:
            if page.is_visible("text=Verificar que usted es un ser humano"):
                print("Verificación de seguridad detectada; esperando 10s...")
                page.wait_for_timeout(10000)
        except Exception:
            pass

        for _ in range(12):
            page.mouse.wheel(0, 1000)
            page.wait_for_timeout(300)

        total = count_product_like_elements(page)
        print("Total elementos tipo producto:", total)
        page.screenshot(path=SCREENSHOT, full_page=True)
        print(f"Screenshot guardado: {SCREENSHOT}")

        try:
            context.close()
        except Exception:
            pass
        try:
            if browser:
                browser.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
