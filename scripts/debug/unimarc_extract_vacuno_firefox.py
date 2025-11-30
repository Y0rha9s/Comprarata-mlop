import argparse
import json
import time
from typing import Dict, List, Optional

try:
    from seleniumwire import webdriver  # type: ignore

    SELENIUM_WIRE_AVAILABLE = True
except Exception:
    from selenium import webdriver

    SELENIUM_WIRE_AVAILABLE = False

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

START_URL = "https://www.unimarc.cl/category/carnes/vacuno"
OUTPUT_JSON = "unimarc_vacuno_products_firefox.json"
OUTPUT_PNG = "unimarc_vacuno_firefox.png"
OUTPUT_PNG_VIEW = "unimarc_vacuno_firefox_view.png"


def build_firefox_normal() -> webdriver.Firefox:
    opts = FirefoxOptions()
    # Reducir fingerprints de automatización
    opts.set_preference("dom.webdriver.enabled", False)
    opts.set_preference(
        "intl.accept_languages", "es-CL,es-ES;q=0.9,en-US;q=0.8,en;q=0.7"
    )
    service = FirefoxService()
    driver = webdriver.Firefox(options=opts, service=service)
    driver.set_page_load_timeout(60)
    try:
        driver.set_window_size(1366, 768)
    except Exception:
        pass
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


def wait_for_products(driver, timeout: int = 25) -> None:
    selectors = [
        ".product-card",
        ".product-item",
        ".shelf-item",
        ".vtex-product-summary-2-x-container",
        "[data-product]",
        "[data-testid*='product']",
        "[class*='ProductCard']",
        "[class*='productCard']",
        "[class*='card']",
        "article[class*='product']",
    ]
    end = time.time() + timeout
    while time.time() < end:
        for sel in selectors:
            try:
                elems = driver.find_elements(By.CSS_SELECTOR, sel)
                if elems:
                    return
            except Exception:
                pass
        time.sleep(0.5)


def _wait_click(driver, locator, timeout: int = 12) -> bool:
    try:
        el = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(locator))
        el.click()
        return True
    except Exception:
        return False


def _force_click_css(driver, selector: str, timeout: int = 8) -> bool:
    try:
        el = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
        )
        try:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
        except Exception:
            pass
        try:
            driver.execute_script("arguments[0].click();", el)
            return True
        except Exception:
            try:
                el.click()
                return True
            except Exception:
                return False
    except Exception:
        return False


def accept_cookies(driver) -> None:
    candidates = [
        (By.CSS_SELECTOR, "#onetrust-accept-btn-handler"),
        (By.CSS_SELECTOR, "button#onetrust-accept-btn-handler"),
        (By.CSS_SELECTOR, "button[aria-label*='Aceptar']"),
        (By.CSS_SELECTOR, "button[class*='accept']"),
        (By.XPATH, "//button[contains(translate(., 'ACEPTAR','aceptar'),'aceptar')]"),
        (By.XPATH, "//a[contains(translate(., 'ACEPTAR','aceptar'),'aceptar')]"),
        (By.XPATH, "//*[contains(., 'Aceptar todas') or contains(., 'Aceptar todo')]"),
    ]
    for loc in candidates:
        if _wait_click(driver, loc, timeout=4):
            print("Cookies: botón de aceptación clicado.")
            time.sleep(0.5)
            return
    print("Cookies: no encontré banner de aceptación o ya estaba cerrado.")


def safe_nav(driver, url: str, retries: int = 2) -> None:
    attempts = max(1, retries)
    for i in range(attempts):
        try:
            driver.get(url)
            print(f"Navegación a: {url} (intento {i+1})")
            # Esperar carga básica del documento
            try:
                WebDriverWait(driver, 15).until(
                    lambda d: d.execute_script("return document.readyState")
                    == "complete"
                )
            except Exception:
                pass
            try:
                if driver.find_elements(By.CSS_SELECTOR, "body"):
                    return
            except Exception:
                pass
        except Exception:
            print("Fallo de navegación, reintentando...")
            time.sleep(2)
    # Intento alternativo: entrar al home y redirigir por JS
    try:
        driver.get("https://www.unimarc.cl/")
        print("Navegación alternativa: home unimarc.")
        time.sleep(1.0)
        driver.execute_script("window.location.href = arguments[0];", url)
        WebDriverWait(driver, 15).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        try:
            if driver.find_elements(By.CSS_SELECTOR, "body"):
                return
        except Exception:
            pass
    except Exception:
        print("No pude navegar a la URL inicial tras reintentos.")
    # Fallback adicional: probar rutas alternativas y luego clic en categorías
    alt_urls = [
        "https://www.unimarc.cl/categoria/carnes/vacuno",
        "https://www.unimarc.cl/carnes/vacuno",
        "https://www.unimarc.cl/category/carnes",
    ]
    for au in alt_urls:
        try:
            driver.get(au)
            print(f"Navegación alternativa a: {au}")
            time.sleep(1.5)
            if driver.find_elements(By.CSS_SELECTOR, "body"):
                return
        except Exception:
            continue
    # Último recurso: desde home, buscar enlace a Carnes/Vacuno
    try:
        driver.get("https://www.unimarc.cl/")
        time.sleep(1.0)
        clicked = False
        if _wait_click(driver, (By.XPATH, "//a[contains(., 'Carnes')]"), timeout=5):
            clicked = True
        if not clicked:
            _wait_click(driver, (By.XPATH, "//a[contains(., 'Vacuno')]"), timeout=5)
        time.sleep(1.0)
    except Exception:
        pass


def open_location_modal(driver) -> bool:
    triggers = [
        (By.XPATH, "//*[contains(., 'Elige un método de entrega')]"),
        (By.XPATH, "//*[contains(., 'Despacho a domicilio')]"),
        (
            By.XPATH,
            "//button[contains(., 'Ingresa tu dirección') or contains(., 'Selecciona tu comuna') or contains(., 'Cambiar dirección') or contains(., 'Elige tu comuna') or contains(., 'Despacho')]",
        ),
        (
            By.CSS_SELECTOR,
            "button[data-testid*='address'], button[data-testid*='location']",
        ),
        (By.CSS_SELECTOR, "[class*='address'], [class*='location'], [id*='address']"),
    ]
    for loc in triggers:
        if _wait_click(driver, loc, timeout=6):
            print("Ubicación: modal disparado.")
            time.sleep(0.5)
            return True
    # Intento adicional con ícono del bloque de entrega (CSS provisto)
    if _force_click_css(
        driver,
        "div.baseContainer_flex-direction--column___pp_t:nth-child(5) > svg:nth-child(1)",
        timeout=6,
    ):
        print("Ubicación: modal disparado (CSS entrega).")
        time.sleep(0.5)
        return True
    print(
        "Ubicación: no encontré botón/modal explícito, intento detectar inputs directamente."
    )
    return False


def set_comuna(driver, comuna: Optional[str]) -> bool:
    if not comuna:
        return False
    inputs = [
        (
            By.XPATH,
            "//input[contains(@placeholder,'Comuna') or contains(@aria-label,'Comuna') or contains(@name,'comuna')]",
        ),
        (By.CSS_SELECTOR, "input[placeholder*='Comuna'], input[aria-label*='Comuna']"),
    ]
    field = None
    for loc in inputs:
        try:
            field = WebDriverWait(driver, 8).until(
                EC.visibility_of_element_located(loc)
            )
            break
        except Exception:
            continue
    if not field:
        print("Ubicación: no encontré campo de 'Comuna'.")
        return False
    try:
        field.clear()
    except Exception:
        pass
    try:
        field.send_keys(comuna)
        time.sleep(0.8)
        field.send_keys(Keys.ARROW_DOWN)
        field.send_keys(Keys.ENTER)
        print(f"Ubicación: comuna seleccionada -> {comuna}")
        time.sleep(0.5)
        return True
    except Exception:
        print("Ubicación: no pude confirmar comuna (sin dropdown).")
        return False


def set_direccion(driver, direccion: Optional[str]) -> bool:
    if not direccion:
        return False
    # Campo de dirección del modal: "Agrega o escoge una dirección"
    inputs = [
        (By.CSS_SELECTOR, "#manualAddress__input"),
        (
            By.XPATH,
            "//input[contains(@placeholder,'Agrega o escoge') or contains(@aria-label,'Agrega o escoge') or contains(@placeholder,'Dirección') or contains(@aria-label,'Dirección') or contains(@name,'address') or contains(@name,'direccion')]",
        ),
    ]
    field = None
    for loc in inputs:
        try:
            field = WebDriverWait(driver, 8).until(
                EC.visibility_of_element_located(loc)
            )
            break
        except Exception:
            continue
    if not field:
        print("Ubicación: no encontré campo de 'Dirección'.")
        return False
    try:
        field.clear()
    except Exception:
        pass
    try:
        field.send_keys(direccion)
        # Espera aparición de sugerencias y selecciona la primera que incluya 'Puerto Montt' si está
        time.sleep(1.2)
        try:
            suggestion = WebDriverWait(driver, 6).until(
                EC.element_to_be_clickable(
                    (
                        By.XPATH,
                        "//*[contains(@role,'option') or contains(@class,'option') or self::li]//*[contains(., 'Puerto Montt') or contains(., 'Dagoberto') or contains(., 'Avenida')][1]",
                    )
                )
            )
            suggestion.click()
        except Exception:
            _force_click_css(
                driver,
                "div.undefined:nth-child(3) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > svg:nth-child(1) > ellipse:nth-child(1)",
                timeout=3,
            )
            # Fallback: selecciona primera sugerencia con teclado
            field.send_keys(Keys.ARROW_DOWN)
            field.send_keys(Keys.ENTER)
        print(f"Ubicación: dirección ingresada/seleccionada -> {direccion}")
        time.sleep(0.5)
        return True
    except Exception:
        print("Ubicación: no pude confirmar dirección (sin sugerencias).")
        return False


def confirm_location(driver) -> None:
    # Botones de confirmación en ambos modales
    buttons = [
        (By.CSS_SELECTOR, "#confirmAddress__button"),
        (By.XPATH, "//button[contains(., 'Confirmar ubicación')]"),
        (By.XPATH, "//button[contains(., 'Confirmar')]"),
        (
            By.XPATH,
            "//button[contains(., 'Guardar') or contains(., 'Aplicar') or contains(., 'Continuar')]",
        ),
    ]
    for loc in buttons:
        if _wait_click(driver, loc, timeout=5):
            print("Ubicación: confirmada/guardada.")
            time.sleep(0.5)
            return
    print("Ubicación: no encontré botón de confirmación (puede ser auto-guardado).")


def choose_delivery_method(driver) -> None:
    # Abre el selector de método y elige "Despacho a domicilio"
    try:
        _wait_click(
            driver,
            (
                By.XPATH,
                "//*[contains(., 'Elige un método de entrega') or contains(., 'Despacho a domicilio')]",
            ),
            timeout=8,
        )
    except Exception:
        pass
    try:
        # CSS provisto para el label/radio de 'Despacho a domicilio'
        if not _force_click_css(
            driver,
            "div.DeliverySelectorContent_boxSelector__L9bQI:nth-child(5) > div:nth-child(3) > label:nth-child(2)",
            timeout=6,
        ):
            _wait_click(
                driver,
                (By.XPATH, "//*[contains(., 'Despacho a domicilio')]"),
                timeout=8,
            )
    except Exception:
        pass
    try:
        if not _wait_click(
            driver, (By.XPATH, "//button[contains(., 'Continuar')]"), timeout=5
        ):
            _wait_click(
                driver, (By.XPATH, "//button[contains(., 'Confirmar')]"), timeout=6
            )
    except Exception:
        pass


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
    # Primero intentar por anchors de productos (product/producto)
    items: List[Dict] = []
    seen = set()

    try:
        anchors = driver.find_elements(
            By.XPATH,
            "//a[contains(@href,'/product/') and @href] | //a[contains(@href,'/producto/') and @href]",
        )
    except Exception:
        anchors = []

    count = len(anchors)
    print(f"Anchors encontrados: {count}")

    for i in range(count):
        if i % 20 == 0:
            print(f"Procesando anchors: {i}/{count} (extraídos: {len(items)})")

        a = anchors[i]

        try:
            # PASO 1: Scroll into view para cargar lazy content
            try:
                driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});", a
                )
                time.sleep(0.2)
            except Exception:
                pass

            # PASO 2: Extraer nombre
            name = ""
            try:
                name = (a.text or "").strip()
            except Exception:
                name = ""
            if not name:
                try:
                    img = a.find_element(By.XPATH, ".//img[@alt]")
                    name = img.get_attribute("alt") or ""
                except Exception:
                    try:
                        # probar h3/h4/span
                        name_el = a.find_element(By.XPATH, ".//h3 | .//h4 | .//span")
                        name = name_el.text or ""
                    except Exception:
                        try:
                            # Fallback al primer renglón visible del anchor
                            name = (a.text or "").split("\n")[0]
                        except Exception:
                            name = ""

            name = clean_text(name)

            # PASO 3: Extraer precio con estrategias múltiples
            price = 0
            price_text = ""

            # Buscar card parent cercano
            card = None
            try:
                card = a.find_element(
                    By.XPATH, "ancestor::*[self::article or self::div or self::li][1]"
                )
            except Exception:
                try:
                    card = a.find_element(
                        By.XPATH, "ancestor::*[self::article or self::div][1]"
                    )
                except Exception:
                    card = None

            # Estrategia 1: CSS selector directo (más rápido que XPath)
            if card is not None and price == 0:
                try:
                    price_el = card.find_element(
                        By.CSS_SELECTOR, "[id^='listPrice__offerPrice']"
                    )
                    price_text = price_el.text or ""
                    price = parse_price(price_text)
                    if price > 0 and i < 10:
                        print(f"  ✅ [{i}] Precio CSS: ${price}")
                except Exception:
                    pass

            # Estrategia 2: XPath más amplio (buscar en cualquier nivel)
            if card is not None and price == 0:
                try:
                    price_el = card.find_element(
                        By.XPATH, ".//*[starts-with(@id,'listPrice__offerPrice')]"
                    )
                    price_text = price_el.text or ""
                    price = parse_price(price_text)
                    if price > 0 and i < 10:
                        print(f"  ✅ [{i}] Precio XPath: ${price}")
                except Exception:
                    pass

            # Estrategia 3: Buscar por clase común de VTEX
            if card is not None and price == 0:
                try:
                    price_el = card.find_element(
                        By.XPATH,
                        ".//*[contains(@class,'sellingPrice') or contains(@class,'price-tag')]",
                    )
                    price_text = price_el.text or ""
                    price = parse_price(price_text)
                    if price > 0 and i < 10:
                        print(f"  ✅ [{i}] Precio clase: ${price}")
                except Exception:
                    pass

            # Estrategia 4: Fallback - cualquier elemento con $
            if card is not None and price == 0:
                try:
                    price_el = card.find_element(By.XPATH, ".//*[contains(text(),'$')]")
                    price_text = price_el.text or ""
                    price = parse_price(price_text)
                    if price > 0 and i < 10:
                        print(f"  ✅ [{i}] Precio fallback: ${price}")
                except Exception:
                    pass

            # DEBUG: Si sigue sin precio en los primeros 3
            if price == 0 and i < 3:
                print(f"\n🔍 DEBUG producto {i}: {name[:50]}")
                try:
                    if card is None:
                        card = a.find_element(By.XPATH, "ancestor::*[1]")
                except Exception:
                    card = None
                try:
                    if card is not None:
                        price_elements = card.find_elements(
                            By.XPATH, ".//*[contains(text(),'$')]"
                        )
                        print(
                            f"  - Elementos con '$' encontrados: {len(price_elements)}"
                        )
                        id_elements = card.find_elements(By.XPATH, ".//*[@id]")
                        print(f"  - Elementos con 'id' encontrados: {len(id_elements)}")
                        for idx, elem in enumerate(id_elements[:3]):
                            try:
                                elem_id = elem.get_attribute("id")
                                print(f"      [{idx}] id='{elem_id}'")
                            except Exception:
                                pass
                except Exception as debug_err:
                    print(f"  - Error en debug: {debug_err}")

            # Guardar resultado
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

    # Fallback: si anchors no dieron suficiente, intentar por tarjetas
    selectors = [
        ".product-card",
        ".product-item",
        ".shelf-item",
        ".product",
        ".vtex-product-summary-2-x-container",
        "[data-product]",
        "[data-testid*='product']",
        "[class*='ProductCard']",
        "[class*='productCard']",
        "[class*='card']",
        "article[class*='product']",
        "li[class*='product']",
    ]

    # Pequeño scroll para forzar carga de tarjetas si el primer intento es pobre
    try:
        driver.execute_script("window.scrollTo(0, 400);")
        time.sleep(0.8)
    except Exception:
        pass

    for sel in selectors:
        try:
            cards = driver.find_elements(By.CSS_SELECTOR, sel)
        except Exception:
            cards = []
        for c in cards:
            try:
                # Intentos robustos para nombre
                name = ""
                try:
                    name_el = c.find_element(
                        By.CSS_SELECTOR,
                        "[class*='name'], [class*='Name'], [data-testid*='name']",
                    )
                    name = name_el.text
                except Exception:
                    try:
                        name_el = c.find_element(
                            By.XPATH,
                            ".//*[self::h1 or self::h2 or self::h3 or self::p or self::span][1]",
                        )
                        name = name_el.text
                    except Exception:
                        # Fallback al primer renglón visible
                        name = c.text.split("\n")[0]
                name = clean_text(name)
                price_text = ""
                try:
                    price_el = c.find_element(
                        By.CSS_SELECTOR,
                        "[class*='price'], [class*='Price'], [data-testid*='price']",
                    )
                    price_text = price_el.text
                except Exception:
                    try:
                        price_el = c.find_element(
                            By.XPATH, ".//*[contains(text(),'$')][1]"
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
    initial_pause: int = 0,
    limit: int = 80,
    comuna: Optional[str] = None,
    direccion: Optional[str] = None,
    nav_retries: int = 2,
    no_scrape: bool = False,
    hold_seconds: int = 0,
):
    driver = build_firefox_normal()
    ua = get_ua(driver)
    if ua:
        print(f"User-Agent activo (Firefox): {ua}")
    safe_nav(driver, START_URL, retries=nav_retries)

    # Cookies
    try:
        accept_cookies(driver)
    except Exception:
        pass

    # Ubicación: comuna y dirección
    try:
        open_location_modal(driver)
        # Seleccionar "Despacho a domicilio" y confirmar si aparece
        try:
            choose_delivery_method(driver)
        except Exception:
            pass
        set_comuna(driver, comuna)
        set_direccion(driver, direccion)
        confirm_location(driver)
    except Exception:
        print(
            "Ubicación: flujo automático no completado (posible layout distinto), continuaré."
        )

    if no_scrape:
        # Captura para que puedas compartir imagen del estado actual
        try:
            driver.save_screenshot(OUTPUT_PNG_VIEW)
            print(f"Captura (vista) guardada: {OUTPUT_PNG_VIEW}")
        except Exception:
            pass
        if hold_seconds == 0:
            print(
                "Modo visual sin scraping: mantendré el navegador abierto hasta que lo cierres manualmente."
            )
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
        else:
            print(
                f"Modo visual sin scraping: esperaré {hold_seconds}s antes de cerrar."
            )
            try:
                time.sleep(hold_seconds)
            except KeyboardInterrupt:
                pass
        try:
            driver.quit()
        except Exception:
            pass
        return

    if initial_pause > 0:
        print(f"Esperando {initial_pause}s antes de extraer (buffer post-setup)...")
        try:
            time.sleep(initial_pause)
        except KeyboardInterrupt:
            pass

    try:
        wait_for_products(driver, timeout=25)
    except Exception:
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
        description="Extractor Unimarc Vacuno en Firefox normal (XHR/DOM)"
    )
    parser.add_argument(
        "--initial-pause",
        type=int,
        default=0,
        help="Espera adicional tras configurar cookies/ubicación (segundos)",
    )
    parser.add_argument(
        "--limit", type=int, default=80, help="Límite de productos a extraer"
    )
    parser.add_argument(
        "--comuna", type=str, default=None, help="Nombre de comuna a seleccionar"
    )
    parser.add_argument(
        "--direccion", type=str, default=None, help="Dirección a ingresar y confirmar"
    )
    parser.add_argument(
        "--nav-retries", type=int, default=2, help="Reintentos de navegación inicial"
    )
    parser.add_argument(
        "--no-scrape",
        action="store_true",
        help="Abrir navegador y configurar, sin extraer productos",
    )
    parser.add_argument(
        "--hold-seconds",
        type=int,
        default=0,
        help="Mantener navegador abierto (0 = hasta cierre manual)",
    )
    args = parser.parse_args()
    main(
        initial_pause=args.initial_pause,
        limit=args.limit,
        comuna=args.comuna,
        direccion=args.direccion,
        nav_retries=args.nav_retries,
        no_scrape=args.no_scrape,
        hold_seconds=args.hold_seconds,
    )
