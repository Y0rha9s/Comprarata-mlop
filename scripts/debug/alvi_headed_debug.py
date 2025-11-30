import os

from playwright.sync_api import sync_playwright


def click_if_visible(page, texts):
    for t in texts:
        try:
            el = page.locator(f"text=/{t}/i").first
            if el and el.is_visible():
                el.click(timeout=3000)
                page.wait_for_timeout(800)
        except Exception:
            pass


def main():
    url = "https://www.alvi.cl/category/lacteos-refrigerados-y-huevos/quesos"
    screenshot_path = os.path.join(
        os.path.dirname(__file__), "..", "..", "alvi_debug.png"
    )

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={"width": 1366, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            ),
        )
        page = context.new_page()
        page.goto(url, timeout=30000)
        page.wait_for_timeout(2000)

        # Cerrar posibles banners/overlays
        click_if_visible(
            page, ["Aceptar", "Entendido", "Cerrar", "Continuar", "Seguir navegando"]
        )
        page.wait_for_timeout(1000)

        # Hacer scroll para cargar contenido
        for _ in range(6):
            page.mouse.wheel(0, 1000)
            page.wait_for_timeout(500)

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
        total = 0
        for sel in selectors:
            try:
                elems = page.query_selector_all(sel)
                if elems:
                    total += len(elems)
            except Exception:
                pass

        try:
            page.screenshot(path=screenshot_path, full_page=True)
        except Exception:
            pass

        print("URL probada:", url)
        print("Elementos tipo producto detectados:", total)
        print("Screenshot:", os.path.abspath(screenshot_path))

        browser.close()


if __name__ == "__main__":
    main()
