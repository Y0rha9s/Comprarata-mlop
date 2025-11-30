#!/usr/bin/env python3
import argparse
import json
import os
import re
import time
from pathlib import Path
from typing import Dict, List, Optional

try:
    from seleniumwire import webdriver  # type: ignore

    SELENIUM_WIRE_AVAILABLE = True
except Exception:
    from selenium import webdriver

    SELENIUM_WIRE_AVAILABLE = False
import random

from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

URL_HOME = "https://www.tottus.cl/tottus-cl"
URL_VACUNO = "https://www.tottus.cl/tottus-cl/lista/CATG27090/Vacuno"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:131.0) Gecko/20100101 Firefox/131.0"
UA_MOBILE = "Mozilla/5.0 (Android 13; Mobile; rv:131.0) Gecko/20100101 Firefox/131.0"
OUTPUT_JSON = "tottus_vacuno_products_firefox_profile.json"
OUTPUT_PNG = "tottus_vacuno_firefox_profile.png"


def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def parse_price(text: str) -> int:
    m = re.search(r"([\d\.]+)", text or "")
    if not m:
        return 0
    try:
        return int(m.group(1).replace(".", ""))
    except Exception:
        return 0


def find_default_firefox_profile() -> Optional[Path]:
    appdata = Path(os.environ.get("APPDATA", str(Path.home())))
    ini_path = appdata / "Mozilla" / "Firefox" / "profiles.ini"
    if not ini_path.exists():
        return None
    content = ini_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    current_section = None
    profile_path = None
    is_default = False
    for line in content:
        line = line.strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            current_section = line[1:-1]
            is_default = False
            profile_path = None
            continue
        if line.lower().startswith("default="):
            try:
                is_default = line.split("=", 1)[1].strip() == "1"
            except Exception:
                is_default = False
        if line.lower().startswith("path="):
            try:
                profile_path = line.split("=", 1)[1].strip()
            except Exception:
                profile_path = None
        if current_section and is_default and profile_path:
            p = profile_path
            # Path can be relative to profiles folder
            if not Path(p).is_absolute():
                p = appdata / "Mozilla" / "Firefox" / p
            return Path(p)
    return None


def build_driver_with_profile(
    override_ua: bool = False, mobile: bool = False
) -> webdriver.Firefox:
    profile_path = find_default_firefox_profile()
    opts = FirefoxOptions()
    opts.set_preference("dom.serviceWorkers.enabled", False)
    # Reduce fingerprints of automation
    opts.set_preference("dom.webdriver.enabled", False)
    if override_ua:
        opts.set_preference("general.useragent.override", UA_MOBILE if mobile else UA)
    # Idioma preferido
    opts.set_preference(
        "intl.accept_languages", "es-CL,es-ES;q=0.9,en-US;q=0.8,en;q=0.7"
    )
    opts.set_preference("privacy.trackingprotection.enabled", False)
    opts.set_preference("network.http.spdy.enabled.http2", True)
    if profile_path and profile_path.exists():
        # Pasar -profile como dos argumentos separados evita errores
        opts.add_argument("-no-remote")
        opts.add_argument("-new-instance")
        opts.add_argument("-profile")
        opts.add_argument(str(profile_path))
    driver = webdriver.Firefox(options=opts, service=FirefoxService())
    driver.set_page_load_timeout(60)
    # Use common desktop viewport instead of maximize
    try:
        if mobile:
            driver.set_window_size(390, 844)
        else:
            driver.set_window_size(1366, 768)
    except Exception:
        pass
    return driver


def dismiss_overlays(driver) -> None:
    candidates_xpath = [
        "//button[contains(., 'Aceptar')]",
        "//button[contains(., 'Entendido')]",
        "//button[contains(., 'Cerrar')]",
        "//a[contains(., 'Aceptar')]",
    ]
    for xp in candidates_xpath:
        try:
            elems = driver.find_elements(By.XPATH, xp)
            if elems:
                elems[0].click()
                time.sleep(0.5)
        except Exception:
            pass


def humanize(driver) -> None:
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
    except Exception:
        return
    actions = ActionChains(driver)
    # Random mouse moves
    for _ in range(5):
        try:
            x = random.randint(50, 800)
            y = random.randint(80, 600)
            actions.move_by_offset(x, y).perform()
            time.sleep(0.2 + random.random() * 0.4)
            actions.move_by_offset(-x, -y).perform()
        except Exception:
            break
    # Gentle scrolls
    for _ in range(8):
        try:
            driver.execute_script(
                "window.scrollBy(0, arguments[0]);", random.randint(200, 500)
            )
            time.sleep(0.2 + random.random() * 0.4)
        except Exception:
            break


def detect_challenge(driver) -> bool:
    texts = [
        "No soy un robot",
        "Checking your browser",
        "Verificando tu navegador",
        "Cloudflare",
    ]
    try:
        body = driver.find_element(By.TAG_NAME, "body").text
        bt = body or ""
        if any(t.lower() in bt.lower() for t in texts):
            return True
    except Exception:
        pass
    # Look for challenge/recaptcha frames
    try:
        frames = driver.find_elements(
            By.XPATH,
            "//iframe[contains(@src,'recaptcha') or contains(@src,'challenge') or contains(@title,'challenge')]",
        )
        if frames:
            return True
    except Exception:
        pass
    return False


def get_profile_ua(driver) -> str:
    try:
        return driver.execute_script("return navigator.userAgent;") or ""
    except Exception:
        return ""


def clear_site_storage(driver) -> None:
    try:
        driver.execute_script("window.localStorage && window.localStorage.clear();")
        driver.execute_script("window.sessionStorage && window.sessionStorage.clear();")
    except Exception:
        pass


def force_goto(driver, url: str, attempts: int = 3, wait_secs: float = 2.0) -> None:
    for i in range(attempts):
        try:
            driver.get(url)
            time.sleep(wait_secs)
            if url.split("/lista/")[-1].split("/")[0] in (driver.current_url or ""):
                return
            # Fallback via JS
            driver.execute_script("window.location.href = arguments[0];", url)
            time.sleep(wait_secs)
            if url.split("/lista/")[-1].split("/")[0] in (driver.current_url or ""):
                return
            # Clear storage and retry
            clear_site_storage(driver)
            time.sleep(0.5)
        except Exception:
            time.sleep(1.0)


def ensure_vacuno(driver) -> None:
    # Intento directo y forzado
    force_goto(driver, URL_VACUNO, attempts=3, wait_secs=1.5)
    if "CATG27090" not in (driver.current_url or ""):
        try:
            # Try via menu path
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            actions = ActionChains(driver)
            actions.send_keys(Keys.ESCAPE).perform()
            time.sleep(0.5 + random.random() * 0.5)
            # Click categories if visible
            for text in ["Categorías", "CATEGORÍAS"]:
                try:
                    elems = driver.find_elements(
                        By.XPATH,
                        f"//button[contains(., '{text}')]|//a[contains(., '{text}')]",
                    )
                    if elems:
                        elems[0].click()
                        time.sleep(0.8 + random.random() * 0.8)
                        break
                except Exception:
                    pass
            # Click Carnes y Pescados
            try:
                elems = driver.find_elements(
                    By.XPATH,
                    "//a[contains(., 'Carnes') or contains(., 'Carnes y Pescados')]",
                )
                if elems:
                    elems[0].click()
                    time.sleep(0.8 + random.random() * 0.8)
            except Exception:
                pass
            # Click Vacuno
            try:
                elems = driver.find_elements(
                    By.XPATH,
                    "//a[contains(@href, 'CATG27090') or contains(., 'Vacuno')]",
                )
                if elems:
                    elems[0].click()
                    time.sleep(1 + random.random())
            except Exception:
                pass
        except Exception:
            pass


def extract_products(driver, limit: int = 50) -> List[Dict]:
    products: List[Dict] = []
    # Scroll to load content
    for _ in range(30):
        try:
            driver.execute_script(
                "window.scrollBy(0, arguments[0]);", random.randint(800, 1400)
            )
            time.sleep(0.2 + random.random() * 0.5)
        except Exception:
            break
    # Candidate selectors
    selectors = [
        "[data-testid*='product' i]",
        "[class*='product-card' i]",
        "[class*='product-item' i]",
        "li[class*='product' i]",
        "div[class*='product' i]",
        "article[class*='product' i]",
    ]
    cards = []
    for sel in selectors:
        try:
            elems = driver.find_elements(By.CSS_SELECTOR, sel)
            cards.extend(elems)
        except Exception:
            pass
    try:
        print(f"Detectadas {len(cards)} tarjetas candidatas para productos.")
    except Exception:
        pass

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
        "span",
    ]

    seen = set()
    for card in cards:
        name = ""
        price = 0
        for sel in name_selectors:
            try:
                el = card.find_element(By.CSS_SELECTOR, sel)
                if el:
                    name = clean_text(el.text)
                    if name:
                        break
            except Exception:
                continue
        for sel in price_selectors:
            try:
                el = card.find_element(By.CSS_SELECTOR, sel)
                if el:
                    price = parse_price(clean_text(el.text))
                    if price:
                        break
            except Exception:
                continue
        key = (name, price)
        if name and key not in seen:
            seen.add(key)
            products.append({"name": name, "price": price})
        if len(products) >= limit:
            break
    return products


def wait_for_products(driver, timeout: int = 25) -> None:
    selectors = [
        "[data-testid*='product' i]",
        "[class*='product-card' i]",
        "[class*='product-item' i]",
        "li[class*='product' i]",
        "div[class*='product' i]",
        "article[class*='product' i]",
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


def harvest_from_network(driver, limit: int = 50) -> List[Dict]:
    products: List[Dict] = []
    if not SELENIUM_WIRE_AVAILABLE:
        return products
    try:
        seen = set()
        for req in driver.requests:  # type: ignore
            if not req.response:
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
            if "CATG27090" not in (req.url or "") and "Vacuno" not in body:
                # Heurística débil: seguimos, pues algunas APIs no incluyen el código en URL
                pass
            try:
                data = json.loads(body)
            except Exception:
                continue
            # Buscar estructuras típicas de productos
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
                name = item.get("name") or item.get("title") or item.get("descripcion")
                price = item.get("price") or item.get("salePrice") or item.get("precio")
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


def main(
    limit: int = 50,
    initial_pause: int = 45,
    override_ua: bool = False,
    mobile: bool = False,
    wait_after_nav: int = 60,
    no_nav: bool = False,
    hold_seconds: int = 0,
):
    driver = build_driver_with_profile(override_ua=override_ua, mobile=mobile)
    try:
        driver.get(URL_HOME)
    except Exception:
        pass
    time.sleep(2)
    dismiss_overlays(driver)
    humanize(driver)
    ua = get_profile_ua(driver)
    if ua:
        print(f"User-Agent activo: {ua}")
    if no_nav:
        # Solo abrir navegador y dejar que el usuario navegue manualmente
        try:
            driver.save_screenshot("tottus_firefox_pre_nav.png")
            print("Captura guardada: tottus_firefox_pre_nav.png")
        except Exception:
            pass
        print(
            "Navega manualmente hacia 'Carnes'/'Vacuno'. Mantendré el navegador abierto."
        )
        if hold_seconds and hold_seconds > 0:
            print(f"Manteniendo la sesión por {hold_seconds}s...")
            try:
                time.sleep(hold_seconds)
            except KeyboardInterrupt:
                pass
        else:
            print("La sesión continuará hasta que cierres Firefox.")
            try:
                while True:
                    try:
                        handles = driver.window_handles
                        if not handles:
                            break
                    except Exception:
                        break
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
        try:
            driver.quit()
        except Exception:
            pass
        return
    # If a challenge page appears, give time for manual resolve
    if detect_challenge(driver):
        print("Detectado desafío anti-bot. Esperando 30s para resolver manualmente...")
        time.sleep(30)
    else:
        print(f"Esperando {initial_pause}s para cookies/Cloudflare/comuna...")
        time.sleep(initial_pause)
    # Captura antes de navegar
    try:
        driver.save_screenshot("tottus_firefox_pre_nav.png")
        print("Captura guardada: tottus_firefox_pre_nav.png")
    except Exception:
        pass

    ensure_vacuno(driver)
    print(f"URL actual: {driver.current_url}")

    # Captura tras navegar
    try:
        driver.save_screenshot("tottus_firefox_after_nav.png")
        print("Captura guardada: tottus_firefox_after_nav.png")
    except Exception:
        pass

    # Second check for challenge after navigation
    if detect_challenge(driver):
        print(
            f"Desafío anti-bot tras navegación. Esperando {wait_after_nav}s para resolver..."
        )
        time.sleep(wait_after_nav)
    else:
        # Espera explícita por productos si no hay challenge
        try:
            wait_for_products(driver, timeout=25)
        except Exception:
            pass

    products = extract_products(driver, limit)
    if not products:
        # Intento de respaldo vía red si el DOM no revela tarjetas
        net_products = harvest_from_network(driver, limit)
        if net_products:
            products = net_products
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
        description="Extractor Tottus Vacuno con perfil de Firefox"
    )
    parser.add_argument(
        "--limit", type=int, default=50, help="Límite de productos únicos a extraer"
    )
    parser.add_argument(
        "--initial-pause",
        type=int,
        default=45,
        help="Pausa inicial para resolver cookies/challenge (segundos)",
    )
    parser.add_argument(
        "--override-ua",
        action="store_true",
        help="Forzar UA específico en lugar del UA del perfil",
    )
    parser.add_argument(
        "--mobile",
        action="store_true",
        help="Simular dispositivo móvil (UA y viewport móviles)",
    )
    parser.add_argument(
        "--wait-after-nav",
        type=int,
        default=60,
        help="Espera tras navegación a Vacuno para resolver challenge (segundos)",
    )
    parser.add_argument(
        "--no-nav",
        action="store_true",
        help="Abrir solo el navegador sin navegar automáticamente",
    )
    parser.add_argument(
        "--hold-seconds",
        type=int,
        default=0,
        help="Mantener sesión esta cantidad de segundos (0 = hasta que cierres Firefox)",
    )
    args = parser.parse_args()
    main(
        limit=args.limit,
        initial_pause=args.initial_pause,
        override_ua=args.override_ua,
        mobile=args.mobile,
        wait_after_nav=args.wait_after_nav,
        no_nav=args.no_nav,
        hold_seconds=args.hold_seconds,
    )


def get_profile_ua(driver) -> str:
    try:
        return driver.execute_script("return navigator.userAgent;") or ""
    except Exception:
        return ""
