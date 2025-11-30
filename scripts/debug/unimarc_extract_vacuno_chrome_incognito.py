import argparse
import json
import time
from typing import Dict, List

try:
    from seleniumwire import webdriver  # type: ignore

    SELENIUM_WIRE_AVAILABLE = True
except Exception:
    from selenium import webdriver

    SELENIUM_WIRE_AVAILABLE = False

from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By

OUTPUT_JSON = "unimarc_vacuno_products_incognito.json"
OUTPUT_PNG = "unimarc_vacuno_incognito.png"


def build_chrome(incognito: bool = True, mobile: bool = False):
    opts = ChromeOptions()
    if incognito:
        opts.add_argument("--incognito")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--lang=es-CL")
    if mobile:
        opts.add_argument("--window-size=390,844")
        opts.add_argument(
            "--user-agent=Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0 Safari/537.36"
        )
    else:
        opts.add_argument("--window-size=1366,768")
    driver = webdriver.Chrome(options=opts, service=ChromeService())
    driver.set_page_load_timeout(60)
    return driver


def get_ua(driver) -> str:
    try:
        return driver.execute_script("return navigator.userAgent;") or ""
    except Exception:
        return ""


def clean_text(s: str) -> str:
    return " ".join(str(s).strip().split())


def parse_price(text: str) -> int:
    t = (text or "").replace(".", "").replace("$", "").replace("\xa0", " ")
    digits = "".join(ch for ch in t if ch.isdigit())
    try:
        return int(digits) if digits else 0
    except Exception:
        return 0


def harvest_from_network(driver, limit: int = 60) -> List[Dict]:
    products: List[Dict] = []
    if not SELENIUM_WIRE_AVAILABLE:
        return products
    try:
        seen = set()
        for req in driver.requests:  # type: ignore
            if not getattr(req, "response", None):
                continue
            ct = req.response.headers.get("Content-Type", "")
            if "application/json" not in ct.lower():
                continue
            body = None
            try:
                body = req.response.body.decode("utf-8", errors="ignore")
            except Exception:
                continue
            if not body:
                continue
            try:
                data = json.loads(body)
            except Exception:
                continue
            candidates = []
            if isinstance(data, dict):
                for key in ("items", "products", "data", "content", "results"):
                    val = data.get(key)
                    if isinstance(val, list):
                        candidates.extend(val)
            elif isinstance(data, list):
                candidates.extend(data)
            for item in candidates:
                if not isinstance(item, dict):
                    continue
                name = (
                    item.get("name")
                    or item.get("title")
                    or item.get("descripcion")
                    or item.get("Nombre")
                )
                price = (
                    item.get("price")
                    or item.get("salePrice")
                    or item.get("precio")
                    or item.get("Precio")
                )
                if isinstance(price, dict):
                    price = price.get("value") or price.get("amount")
                if isinstance(price, str):
                    price = parse_price(price)
                if isinstance(price, (int, float)):
                    price = int(price)
                name = clean_text(str(name or ""))
                if not name:
                    continue
                key = (name, price or 0)
                if key in seen:
                    continue
                seen.add(key)
                products.append({"name": name, "price": price or 0})
                if len(products) >= limit:
                    return products
    except Exception:
        pass
    return products


def extract_products_dom(driver, limit: int = 60) -> List[Dict]:
    selectors = [
        ".product-card",
        ".product-item",
        ".shelf-item",
        ".product",
        ".vtex-product-summary-2-x-container",
    ]
    items: List[Dict] = []
    seen = set()
    for sel in selectors:
        try:
            cards = driver.find_elements(By.CSS_SELECTOR, sel)
        except Exception:
            cards = []
        for c in cards:
            try:
                name = c.text.split("\n")[0]
                name = clean_text(name)
                price_text = ""
                try:
                    price_el = c.find_element(
                        By.CSS_SELECTOR, "[class*='price'], [class*='Price']"
                    )
                    price_text = price_el.text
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


def main(
    start_url: str = "", hold_seconds: int = 90, mobile: bool = False, limit: int = 60
):
    driver = build_chrome(incognito=True, mobile=mobile)
    ua = get_ua(driver)
    if ua:
        print(f"User-Agent activo (Chrome): {ua}")
    if start_url:
        try:
            driver.get(start_url)
            print(f"Abrí Chrome en incógnito en: {start_url}")
        except Exception:
            print("No pude navegar a la URL inicial, pero el navegador está abierto.")
    print("Navega manualmente a la categoría 'Vacuno' y espera a que cargue.")
    print(f"Mantendré la sesión {hold_seconds}s antes de intentar extraer.")
    try:
        time.sleep(hold_seconds)
    except KeyboardInterrupt:
        pass

    products = harvest_from_network(driver, limit)
    if not products:
        products = extract_products_dom(driver, limit)
    print(f"Extraídos {len(products)} productos (únicos). Guardando {OUTPUT_JSON}...")
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=2)
    print(f"Archivo guardado: {OUTPUT_JSON}")

    try:
        driver.save_screenshot(OUTPUT_PNG)
        print(f"Captura guardada: {OUTPUT_PNG}")
    except Exception:
        pass

    try:
        driver.quit()
    except Exception:
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extractor Unimarc Vacuno en Chrome incógnito (XHR/DOM)"
    )
    parser.add_argument(
        "--start-url",
        type=str,
        default="https://www.unimarc.cl/",
        help="URL inicial para abrir en el navegador",
    )
    parser.add_argument(
        "--hold-seconds",
        type=int,
        default=90,
        help="Tiempo para que el usuario navegue antes de extraer",
    )
    parser.add_argument(
        "--mobile",
        action="store_true",
        help="Simular dispositivo móvil (UA y viewport móviles)",
    )
    parser.add_argument(
        "--limit", type=int, default=60, help="Límite de productos a extraer"
    )
    args = parser.parse_args()
    main(
        start_url=args.start_url,
        hold_seconds=args.hold_seconds,
        mobile=args.mobile,
        limit=args.limit,
    )
