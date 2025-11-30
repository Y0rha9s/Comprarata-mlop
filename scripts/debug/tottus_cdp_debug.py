#!/usr/bin/env python3
"""
Conecta con el navegador normal (Chrome/Edge) vía CDP para reutilizar
la sesión real del usuario y contar elementos tipo producto en Tottus.

Instrucciones previas:
- Abre tu navegador con depuración remota activada en el puerto 9222.
  Ejemplos (ejecuta en Ejecutar / PowerShell, adaptando la ruta si hace falta):
    Chrome: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222
    Edge:   "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" --remote-debugging-port=9222

  También puedes cerrar todas las ventanas y abrir una nueva con ese parámetro.
  Esto NO borra tu perfil; solo habilita el puerto de depuración.
"""


import requests
from playwright.sync_api import sync_playwright

URL = "https://www.tottus.cl/tottus-cl/lista/CATG27090/Vacuno"
CDP_URL = "http://localhost:9222"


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


def ensure_cdp_available():
    try:
        r = requests.get(CDP_URL + "/json/version", timeout=3)
        r.raise_for_status()
        return True
    except Exception:
        return False


def main():
    if not ensure_cdp_available():
        print(
            "No se detecta un navegador con depuración remota en 9222.\n"
            "Por favor, abre Chrome/Edge con --remote-debugging-port=9222 y vuelve a ejecutar."
        )
        return

    with sync_playwright() as p:
        # Conecta al navegador ya abierto (con tu perfil y cookies reales)
        browser = p.chromium.connect_over_cdp(CDP_URL)
        # Usa el primer contexto existente; si no hay, crea uno
        context = browser.contexts[0] if browser.contexts else browser.new_context()
        page = context.new_page()
        page.set_default_timeout(60000)
        page.set_default_navigation_timeout(60000)

        page.goto(URL)
        page.wait_for_timeout(3000)

        # Si aparece verificación de humano, espera unos segundos a que termine
        try:
            if page.is_visible("text=Verificar que usted es un ser humano"):
                print("Verificación de seguridad detectada; esperando 10s...")
                page.wait_for_timeout(10000)
        except Exception:
            pass

        # Scroll para cargar producto
        for _ in range(12):
            page.mouse.wheel(0, 1000)
            page.wait_for_timeout(300)

        total = count_product_like_elements(page)
        print("Total elementos tipo producto:", total)
        page.screenshot(path="tottus_vacuno_cdp.png", full_page=True)
        print("Screenshot guardado: tottus_vacuno_cdp.png")

        # Cierra solo la conexión (no cierra tu navegador)
        browser.close()


if __name__ == "__main__":
    main()
