#!/usr/bin/env python3
"""
Debug visual para categoría de Tottus (modo no-headless).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from playwright.sync_api import sync_playwright

URL = "https://www.tottus.cl/tottus-cl/lista/CATG27090/Vacuno"
STORAGE_STATE = Path(__file__).resolve().parent / "storage_state_tottus.json"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=150)
        # Reutiliza sesión si existe, para conservar cookies y selección de comuna/tienda
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            storage_state=str(STORAGE_STATE) if STORAGE_STATE.exists() else None,
        )
        page = context.new_page()
        page.goto(URL, timeout=60000)
        page.wait_for_timeout(2500)

        # Pausa para permitir interacción manual (aceptar cookies y elegir comuna/tienda si aplica)
        try:
            input(
                "Interacciona en la ventana (acepta cookies y selecciona comuna/tienda si aplica). Presiona Enter aquí para continuar..."
            )
        except Exception:
            pass

        # Cerrar overlays comunes si existen
        candidates = [
            "button:has-text('Aceptar')",
            "button:has-text('Entendido')",
            "button:has-text('No gracias')",
            "[aria-label*='cerrar' i]",
            "[class*='close' i]",
        ]
        for sel in candidates:
            try:
                if page.is_visible(sel):
                    page.click(sel)
                    page.wait_for_timeout(600)
            except Exception:
                pass

        # Scroll para cargar contenido
        for _ in range(12):
            page.mouse.wheel(0, 1000)
            page.wait_for_timeout(350)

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

        print("Total elementos tipo producto:", total)
        page.screenshot(path="tottus_vacuno_debug.png", full_page=True)
        print("Screenshot guardado: tottus_vacuno_debug.png")

        # Guarda el estado de la sesión para próximos reintentos
        try:
            context.storage_state(path=str(STORAGE_STATE))
        except Exception:
            pass

        browser.close()


if __name__ == "__main__":
    main()
