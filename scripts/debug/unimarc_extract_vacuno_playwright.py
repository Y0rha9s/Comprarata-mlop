import argparse
import json
from typing import Dict, List

from playwright.sync_api import sync_playwright

START_URL = "https://www.unimarc.cl/category/carnes/vacuno"
OUTPUT_JSON = "unimarc_vacuno_products_playwright.json"
OUTPUT_PNG = "unimarc_vacuno_playwright.png"


def clean_text(s: str) -> str:
    return " ".join(str(s or "").strip().split())


def parse_price(text: str) -> int:
    t = (text or "").replace(".", "").replace("$", "").replace("\xa0", " ")
    digits = "".join(ch for ch in t if ch.isdigit())
    try:
        return int(digits) if digits else 0
    except Exception:
        return 0


def _find_price_in_card(card, i: int) -> int:
    """Intentar extraer precio desde un contenedor de tarjeta con varias estrategias."""
    price = 0
    # Estrategia 1: CSS id 'listPrice__offerPrice'
    try:
        el = card.query_selector("[id^='listPrice__offerPrice']")
        if el:
            price = parse_price(el.inner_text())
            if price > 0 and i < 10:
                print(f"  ✅ [{i}] Precio CSS: ${price}")
    except Exception:
        pass
    # Estrategia 2: XPath starts-with id
    if price == 0:
        try:
            el = card.query_selector(
                "xpath=.//*[starts-with(@id,'listPrice__offerPrice')]"
            )
            if el:
                price = parse_price(el.inner_text())
                if price > 0 and i < 10:
                    print(f"  ✅ [{i}] Precio XPath: ${price}")
        except Exception:
            pass
    # Estrategia 3: clases comunes de VTEX
    if price == 0:
        try:
            el = card.query_selector(
                "xpath=.//*[contains(@class,'sellingPrice') or contains(@class,'price-tag')]"
            )
            if el:
                price = parse_price(el.inner_text())
                if price > 0 and i < 10:
                    print(f"  ✅ [{i}] Precio clase: ${price}")
        except Exception:
            pass
    # Estrategia 4: cualquier elemento con '$'
    if price == 0:
        try:
            el = card.query_selector("xpath=.//*[contains(text(),'$')]")
            if el:
                price = parse_price(el.inner_text())
                if price > 0 and i < 10:
                    print(f"  ✅ [{i}] Precio fallback: ${price}")
        except Exception:
            pass
    return price


def _price_via_ancestors(a, i: int) -> int:
    """Buscar precio subiendo niveles de ancestros desde el anchor."""
    price = 0
    try:
        ancestors = a.locator(
            "xpath=ancestor::*[self::article or self::div or self::li]"
        )
        count = ancestors.count()
        for j in range(min(3, count)):
            try:
                card = ancestors.nth(j)
                card.wait_for(state="attached", timeout=1000)
                p = _find_price_in_card(card, i)
                if p > 0:
                    print(f"  ↗️ Precio encontrado en ancestro nivel {j+1}")
                    price = p
                    break
            except Exception:
                continue
    except Exception:
        pass
    return price


def _price_by_y_correlation(page, a, i: int, threshold_px: int = 200) -> int:
    """Correlacionar precio por cercanía vertical (bounding box) al anchor."""
    price = 0
    try:
        ah = a.element_handle()
        if not ah:
            return 0
        abox = ah.bounding_box()
        if not abox:
            return 0
        ay = abox.get("y", 0) or 0
        # candidatos de precio en la página
        cand = page.locator(
            "[id^='listPrice__offerPrice'], [class*='sellingPrice'], [class*='price-tag']"
        )
        handles = cand.element_handles()
        best_dist = 999999
        for h in handles:
            try:
                pb = h.bounding_box()
                if not pb:
                    continue
                dy = abs((pb.get("y", 0) or 0) - ay)
                if dy < threshold_px:
                    t = h.text_content() or ""
                    p = parse_price(t)
                    if p > 0 and dy < best_dist:
                        best_dist = dy
                        price = p
            except Exception:
                continue
        if price > 0 and i < 10:
            print(f"  ✅ [{i}] Precio por posición: ${price} (Δy<{threshold_px}px)")
    except Exception:
        pass
    return price


def accept_cookies(page) -> None:
    candidates = [
        "#onetrust-accept-btn-handler",
        "button#onetrust-accept-btn-handler",
        "text=/Aceptar/i",
        "text=/Aceptar todas|Aceptar todo/i",
    ]
    for sel in candidates:
        try:
            el = page.locator(sel).first
            if el and el.is_visible():
                el.click(timeout=3000)
                page.wait_for_timeout(500)
                return
        except Exception:
            pass


def extract_products_dom(page, limit: int = 60) -> List[Dict]:
    items: List[Dict] = []
    seen = set()

    # Anchors de producto (dos patrones comunes)
    try:
        anchors = page.query_selector_all(
            "xpath=//a[contains(@href,'/product/') and @href] | //a[contains(@href,'/producto/') and @href]"
        )
    except Exception:
        anchors = []

    count = len(anchors)
    print(f"Anchors encontrados: {count}")

    for i, a in enumerate(anchors):
        if i % 20 == 0:
            print(f"Procesando anchors: {i}/{count} (extraídos: {len(items)})")

        try:
            # Scroll para cargar contenido lazy
            try:
                a.scroll_into_view_if_needed(timeout=2000)
                page.wait_for_timeout(200)
            except Exception:
                pass

            # Nombre
            name = ""
            try:
                name = clean_text(a.inner_text())
            except Exception:
                name = ""
            if not name:
                try:
                    img = a.query_selector("xpath=.//img[@alt]")
                    if img:
                        name = clean_text(img.get_attribute("alt") or "")
                except Exception:
                    pass
            if not name:
                try:
                    name_el = a.query_selector("xpath=.//h3 | .//h4 | .//span")
                    if name_el:
                        name = clean_text(name_el.inner_text())
                except Exception:
                    pass
            if not name:
                try:
                    t = a.inner_text()
                    name = clean_text(t.split("\n")[0])
                except Exception:
                    name = ""

            # PASO 3 MEJORADO: Precio por ancestros y por posición
            price = 0
            # 3.a) subir por ancestros y buscar precio
            price = _price_via_ancestors(a, i)
            # 3.b) fallback: correlación por posición si sigue en 0
            if price == 0:
                price = _price_by_y_correlation(page, a, i, threshold_px=200)

            # Debug en primeras anclas si no hay precio
            if price == 0 and i < 3:
                print(f"\n🔍 DEBUG producto {i}: {name[:50]}")
                try:
                    ancestors = a.locator(
                        "xpath=ancestor::*[self::article or self::div or self::li]"
                    )
                    cnt = min(3, ancestors.count())
                    for j in range(cnt):
                        try:
                            card = ancestors.nth(j)
                            card.wait_for(state="attached", timeout=800)
                            has_dollar = card.query_selector_all(
                                "xpath=.//*[contains(text(),'$')]"
                            )
                            ids = card.query_selector_all("xpath=.//*[@id]")
                            print(
                                f"  - Nivel {j+1}: '$'={len(has_dollar)}, ids={len(ids)}"
                            )
                            for idx, el in enumerate(ids[:3]):
                                try:
                                    elem_id = el.get_attribute("id")
                                    print(f"      [{idx}] id='{elem_id}'")
                                except Exception:
                                    pass
                        except Exception:
                            continue
                except Exception as debug_err:
                    print(f"  - Error en debug: {debug_err}")

            key = (name, price)
            if name and key not in seen:
                seen.add(key)
                items.append({"name": name, "price": price})
                if len(items) <= 10:
                    print(f"Añadido: {name} | ${price}")
                if len(items) >= limit:
                    print(f"✅ Límite alcanzado ({limit}).")
                    return items

        except Exception as e:
            if i < 5:
                print(f"  ❌ Error general en anchor {i}: {str(e)[:100]}")
            continue

    # Fallback por tarjetas si anchors fueron insuficientes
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

    try:
        page.evaluate("window.scrollTo(0, 400)")
        page.wait_for_timeout(800)
    except Exception:
        pass

    for sel in selectors:
        try:
            cards = page.query_selector_all(sel)
        except Exception:
            cards = []
        for c in cards:
            try:
                name = ""
                try:
                    name_el = c.query_selector(
                        "[class*='name'], [class*='Name'], [data-testid*='name']"
                    )
                    if name_el:
                        name = clean_text(name_el.inner_text())
                except Exception:
                    try:
                        name_el = c.query_selector(
                            "xpath=.//*[self::h1 or self::h2 or self::h3 or self::p or self::span][1]"
                        )
                        if name_el:
                            name = clean_text(name_el.inner_text())
                    except Exception:
                        try:
                            t = c.inner_text()
                            name = clean_text(t.split("\n")[0])
                        except Exception:
                            name = ""

                price_text = ""
                try:
                    price_el = c.query_selector(
                        "[class*='price'], [class*='Price'], [data-testid*='price']"
                    )
                    if price_el:
                        price_text = price_el.inner_text()
                except Exception:
                    try:
                        price_el = c.query_selector(
                            "xpath=.//*[contains(text(),'$')][1]"
                        )
                        if price_el:
                            price_text = price_el.inner_text()
                    except Exception:
                        pass

                price = parse_price(price_text)
                key = (name, price)
                if name and key not in seen:
                    seen.add(key)
                    items.append({"name": name, "price": price})
                    if len(items) >= limit:
                        return items
            except Exception:
                continue

    return items


def main(initial_pause: int = 0, limit: int = 80):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()

        page.goto(START_URL, timeout=30000)
        page.wait_for_timeout(1000)
        accept_cookies(page)

        if initial_pause > 0:
            print(f"Esperando {initial_pause}s antes de extraer...")
            page.wait_for_timeout(initial_pause * 1000)

        # Intentar esperar algo de contenido
        try:
            page.wait_for_timeout(800)
        except Exception:
            pass

        products = extract_products_dom(page, limit=limit)

        try:
            page.screenshot(path=OUTPUT_PNG, full_page=True)
            print(f"Captura guardada: {OUTPUT_PNG}")
        except Exception:
            pass

        try:
            with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
                json.dump(products, f, ensure_ascii=False, indent=2)
            print(f"Productos guardados: {OUTPUT_JSON} (total: {len(products)})")
        except Exception:
            pass

        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extractor Unimarc Vacuno con Playwright (anchors multi-estrategia)"
    )
    parser.add_argument(
        "--initial-pause",
        type=int,
        default=0,
        help="Espera adicional antes de extraer (segundos)",
    )
    parser.add_argument(
        "--limit", type=int, default=80, help="Límite de productos a extraer"
    )
    args = parser.parse_args()
    main(initial_pause=args.initial_pause, limit=args.limit)
