import argparse
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService


def build_chrome(incognito: bool = True, mobile: bool = False):
    opts = ChromeOptions()
    # Incognito mode
    if incognito:
        opts.add_argument("--incognito")
    # Reduce automation fingerprints
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--lang=es-CL")
    # Viewport / UA for mobile if requested
    if mobile:
        opts.add_argument("--window-size=390,844")
        opts.add_argument(
            "--user-agent=Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0 Safari/537.36"
        )
    else:
        opts.add_argument("--window-size=1366,768")

    # Selenium Manager will fetch the proper driver
    driver = webdriver.Chrome(options=opts, service=ChromeService())
    driver.set_page_load_timeout(60)
    return driver


def get_ua(driver) -> str:
    try:
        return driver.execute_script("return navigator.userAgent;") or ""
    except Exception:
        return ""


def main(
    incognito: bool = True,
    mobile: bool = False,
    hold_seconds: int = 0,
    start_url: str = "",
):
    driver = build_chrome(incognito=incognito, mobile=mobile)
    ua = get_ua(driver)
    if ua:
        print(f"User-Agent activo (Chrome): {ua}")
    if start_url:
        try:
            driver.get(start_url)
            print(f"Abrí Chrome en modo incógnito en: {start_url}")
        except Exception:
            print("No pude navegar a la URL inicial, pero el navegador está abierto.")
    else:
        print("Abrí Chrome en modo incógnito. Puedes navegar manualmente.")
    print("No cerraré otras ventanas activas.")

    # Mantener la sesión viva
    if hold_seconds and hold_seconds > 0:
        print(f"Manteniendo la sesión por {hold_seconds}s...")
        try:
            time.sleep(hold_seconds)
        except KeyboardInterrupt:
            pass
    else:
        print("La sesión continuará hasta que cierres la ventana de Chrome.")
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Abrir Chrome en modo incógnito para navegación manual"
    )
    parser.add_argument(
        "--no-incognito", action="store_true", help="No usar modo incógnito"
    )
    parser.add_argument(
        "--mobile",
        action="store_true",
        help="Simular dispositivo móvil (UA y viewport móviles)",
    )
    parser.add_argument(
        "--hold-seconds",
        type=int,
        default=0,
        help="Mantener sesión esta cantidad de segundos (0 = hasta que cierres Chrome)",
    )
    parser.add_argument(
        "--start-url", type=str, default="", help="URL inicial a abrir en el navegador"
    )
    args = parser.parse_args()
    main(
        incognito=(not args.no_incognito),
        mobile=args.mobile,
        hold_seconds=args.hold_seconds,
        start_url=args.start_url,
    )
