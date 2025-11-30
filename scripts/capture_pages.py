import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright


def capture_url(url: str, out_path: Path, width: int = 1366, height: int = 900) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.goto(url, wait_until="networkidle", timeout=60000)
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(out_path), full_page=True)
        browser.close()


def main():
    parser = argparse.ArgumentParser(description="Captura screenshots de URLs usando Playwright")
    parser.add_argument("--mlflow_url", type=str, required=True, help="URL de MLflow UI")
    parser.add_argument("--dashboard_url", type=str, required=True, help="URL del dashboard Streamlit")
    parser.add_argument("--out_mlflow", type=str, default="mlflow_ui.png", help="Ruta de salida para MLflow")
    parser.add_argument("--out_dashboard", type=str, default="dashboard_main.png", help="Ruta de salida para dashboard")
    args = parser.parse_args()

    # Capturas con tolerancia a errores para continuar si una falla
    try:
        capture_url(args.mlflow_url, Path(args.out_mlflow))
    except Exception as e:
        print(f"[WARN] Falló captura MLflow: {e}")
    try:
        capture_url(args.dashboard_url, Path(args.out_dashboard))
    except Exception as e:
        print(f"[WARN] Falló captura Dashboard: {e}")


if __name__ == "__main__":
    main()