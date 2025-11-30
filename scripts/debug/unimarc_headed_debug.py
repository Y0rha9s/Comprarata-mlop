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
    url = "https://www.unimarc.cl/category/quesos-y-fiambres/fiambres-y-embutidos"
    screenshot_path = os.path.join(
        os.path.dirname(__file__), "..", "..", "unimarc_debug.png"
    )

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()
        page.goto(url, timeout=30000)
        page.wait_for_timeout(2000)

        # Cerrar posibles banners/overlays y elegir método de entrega
        click_if_visible(
            page,
            [
                "Aceptar",
                "Entendido",
                "Cerrar",
                "Continuar",
                "Seguir navegando",
                "Ir a comprar",
                "Compra online",
                "Comprar online",
                "Elige un método de entrega",
                "Despacho a domicilio",
                "Retiro en tienda",
                "Selecciona tu comuna",
                "Selecciona comuna",
            ],
        )

        page.wait_for_timeout(1500)

        # Intentar abrir menú de categorías y navegar a Carnes/Pescados
        click_if_visible(
            page,
            ["Categorías", "Categorias", "Carnes y Pescados", "Carnes", "Pescados"],
        )
        page.wait_for_timeout(1500)

        # Intentar encontrar tarjetas de producto por varios selectores comunes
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

        # Guardar screenshot para depuración visual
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
