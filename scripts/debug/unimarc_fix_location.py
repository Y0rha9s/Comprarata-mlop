"""
Scraper de Unimarc con selectores EXACTOS basados en análisis del HTML
"""

import json
import re
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


def scrape_unimarc_fixed():
    """Scraper con selectores exactos de Unimarc"""

    print("=" * 60)
    print("🛒 SCRAPER UNIMARC - VERSIÓN CORREGIDA")
    print("=" * 60)

    products = []

    with sync_playwright() as p:
        print("\n📱 Abriendo navegador...")
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )
        page = context.new_page()

        try:
            # Ir a categoría de carnes directamente
            print("\n🌐 Navegando a Unimarc - Carnes y Pescados...")

            # URLs a probar
            urls_to_try = [
                "https://www.unimarc.cl/carnes-y-pescados",
                "https://www.unimarc.cl/categoria/carnes-y-pescados",
                "https://www.unimarc.cl",
            ]

            page_loaded = False
            for url in urls_to_try:
                try:
                    print(f"🔗 Intentando: {url}")
                    page.goto(url, timeout=30000)
                    page.wait_for_timeout(3000)
                    page_loaded = True
                    print(f"✅ Cargado: {url}")
                    break
                except Exception as e:
                    print(f"❌ Falló: {e}")
                    continue

            if not page_loaded:
                print("❌ No se pudo cargar ninguna URL")
                return []

            # Captura inicial
            page.screenshot(path="artifacts/capturas/unimarc_fixed_1_inicial.png")

            # Cerrar modales molestos
            print("\n🚫 Cerrando modales...")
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
                        print(f"  ✅ Cerrado modal: {selector}")
                except:
                    pass

            # Si estamos en home, navegar a carnes
            if "unimarc.cl" == page.url or page.url.endswith("/"):
                print("\n🥩 Navegando a categoría de carnes...")
                try:
                    # Buscar link de carnes
                    carnes_link = page.locator('a[href*="carnes"]').first
                    if carnes_link.is_visible(timeout=5000):
                        carnes_link.click(timeout=5000)
                        page.wait_for_timeout(3000)
                        print("✅ Navegado a carnes")
                except Exception as e:
                    print(f"⚠️ No se pudo navegar: {e}")

            # Scroll para cargar productos
            print("\n📜 Haciendo scroll...")
            for i in range(8):
                page.mouse.wheel(0, 2000)
                page.wait_for_timeout(1500)
                print(f"  Scroll {i+1}/8")

            page.screenshot(path="artifacts/capturas/unimarc_fixed_2_scroll.png")

            # ============================================================
            # EXTRACCIÓN CON SELECTORES EXACTOS
            # ============================================================
            print("\n🔍 Extrayendo productos con selectores exactos...")

            # SELECTOR EXACTO basado en el HTML real
            # Buscamos sections con id que empiece con "shelf__vertical--"
            product_sections = page.query_selector_all(
                'section[id^="shelf__vertical--"]'
            )

            print(f"✅ Encontrados {len(product_sections)} contenedores de productos")

            for idx, section in enumerate(product_sections[:50], 1):
                try:
                    # NOMBRE del producto (clase exacta del HTML)
                    name_selector = "p.Shelf_nameProduct__0KIRG"
                    name_el = section.query_selector(name_selector)
                    name = name_el.inner_text().strip() if name_el else None

                    # MARCA del producto
                    brand_selector = "p.Shelf_brandText__vmuWJ"
                    brand_el = section.query_selector(brand_selector)
                    brand = brand_el.inner_text().strip() if brand_el else ""

                    # PRECIO (clase exacta que tiene el texto rojo)
                    price_selector = "p.Text_text--primary__lzNzV"
                    price_el = section.query_selector(price_selector)
                    price_text = price_el.inner_text().strip() if price_el else None

                    if not name or not price_text:
                        continue

                    # Limpiar precio: "$7.796" -> 7796
                    price_match = re.search(r"\$\s*([0-9.]+)", price_text)
                    if price_match:
                        price_str = price_match.group(1).replace(
                            ".", ""
                        )  # Quitar puntos
                        price = float(price_str)

                        if price > 100:  # Precio válido
                            product = {
                                "nombre": f"{brand} {name}".strip() if brand else name,
                                "precio": price,
                                "supermercado": "Unimarc",
                                "categoria": "Carnes y Pescados",
                                "marca": brand,
                                "url": page.url,
                            }
                            products.append(product)
                            print(
                                f"  ✅ {idx}. {product['nombre'][:50]}... - ${price:,.0f}"
                            )

                except Exception as e:
                    print(f"  ⚠️ Error en producto {idx}: {e}")
                    continue

            # ============================================================
            # RESULTADOS
            # ============================================================
            print("\n" + "=" * 60)
            print(f"📊 RESULTADO: {len(products)} productos extraídos")
            print("=" * 60)

            if products:
                # Guardar JSON
                output_file = Path("artifacts/json/unimarc_products_FINAL.json")
                output_file.parent.mkdir(exist_ok=True, parents=True)

                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(products, f, indent=2, ensure_ascii=False)

                print(f"\n💾 Guardado en: {output_file}")

                # Resumen
                print("\n📋 RESUMEN:")
                print(f"  Total productos: {len(products)}")
                print(
                    f"  Precio promedio: ${sum(p['precio'] for p in products) / len(products):,.0f}"
                )
                print(f"  Precio mínimo: ${min(p['precio'] for p in products):,.0f}")
                print(f"  Precio máximo: ${max(p['precio'] for p in products):,.0f}")

                print("\n🔝 Top 10 productos:")
                for i, p in enumerate(products[:10], 1):
                    print(f"  {i}. {p['nombre'][:60]} - ${p['precio']:,.0f}")
            else:
                print("\n❌ NO se extrajeron productos")

            # Captura final
            page.screenshot(path="artifacts/capturas/unimarc_fixed_3_final.png")

            print("\n⏳ Esperando 3 segundos antes de cerrar...")
            time.sleep(3)

        except Exception as e:
            print(f"\n❌ ERROR: {e}")
            import traceback

            traceback.print_exc()

            try:
                page.screenshot(path="artifacts/capturas/unimarc_fixed_ERROR.png")
            except:
                pass

        finally:
            browser.close()

    return products


if __name__ == "__main__":
    products = scrape_unimarc_fixed()

    if products:
        print("\n✅ ÉXITO - Productos listos para insertar en BD")
    else:
        print("\n❌ FALLÓ - Revisar capturas en artifacts/capturas/")
