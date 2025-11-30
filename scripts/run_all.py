import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run_cmd(cmd, cwd=None):
    """Run a shell command and stream output. Returns (exit_code, output_text)."""
    print(f"\n> Ejecutando: {cmd}")
    result = subprocess.run(
        cmd,
        cwd=cwd or PROJECT_ROOT,
        shell=True,
        text=True,
        capture_output=True,
    )
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def ensure_mlflow_local():
    """Ensure local MLflow tracking directory exists and set env var to file mode."""
    tracking_dir = PROJECT_ROOT / "mlflow_tracking"
    tracking_dir.mkdir(parents=True, exist_ok=True)
    (tracking_dir / "artifacts").mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MLFLOW_TRACKING_URI", f"file:///{tracking_dir}")
    print(f"MLflow tracking URI: {os.environ['MLFLOW_TRACKING_URI']}")


def run_tests():
    print("\n=== Paso 1: Ejecutar tests ===")
    returncode, _ = run_cmd(f"{sys.executable} -m pytest -q", cwd=PROJECT_ROOT)
    if returncode != 0:
        print("⚠️ Algunas pruebas fallaron. Revisa el output anterior.")
    else:
        print("✅ Tests completados correctamente.")
    return returncode == 0


def run_consistency_validation():
    print("\n=== Paso 2: Validación de consistencia de datos ===")
    script_path = PROJECT_ROOT / "scripts" / "validation" / "check_data_consistency.py"
    if not script_path.exists():
        print("⚠️ No se encontró el validador de consistencia.")
        return False

    returncode, _ = run_cmd(f"{sys.executable} {script_path}")
    report_path = PROJECT_ROOT / "consistency_report.json"
    if report_path.exists():
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
            print("\nResumen del reporte de consistencia:")
            print(
                json.dumps(report.get("summary", report), ensure_ascii=False, indent=2)
            )
        except Exception as e:
            print(f"⚠️ No se pudo leer el reporte de consistencia: {e}")
    else:
        print("⚠️ No se encontró 'consistency_report.json' tras la validación.")
    return returncode == 0


def run_scraping_sample(max_pages: int = 1):
    print("\n=== Paso opcional: Muestreo de scraping ===")
    ensure_mlflow_local()
    try:
        # Import dinámico para evitar problemas de path
        sys.path.insert(0, str(PROJECT_ROOT / "src"))
        from comprarata_mlops.pipelines.scraping.nodes import (
            scrape_chilean_supermarkets,
        )

        df = scrape_chilean_supermarkets(max_pages=max_pages)
        if df is not None and not df.empty:
            print(f"✅ Muestreo scraping OK: {len(df)} productos")
            print(df[["nombre", "precio", "tienda", "categoria"]].head())
            return True
        else:
            print("⚠️ Muestreo scraping sin productos.")
            return False
    except Exception as e:
        print(f"❌ Error ejecutando scraping de muestra: {e}")
        return False


def run_ml_training():
    print("\n=== Paso opcional: Entrenamiento ML (script de prueba) ===")
    script_path = PROJECT_ROOT / "test_ml_pipeline.py"
    if not script_path.exists():
        print("⚠️ No se encontró 'test_ml_pipeline.py'.")
        return False
    returncode, _ = run_cmd(f"{sys.executable} {script_path}")
    return returncode == 0


def main():
    parser = argparse.ArgumentParser(
        description="Orquestador para ejecutar el proyecto en orden claro"
    )
    parser.add_argument(
        "--scraping-sample",
        action="store_true",
        help="Ejecuta un muestreo de scraping (max_pages=1)",
    )
    parser.add_argument(
        "--ml-training",
        action="store_true",
        help="Ejecuta el script de entrenamiento ML de prueba",
    )
    args = parser.parse_args()

    print("=== CompraRata MLOps: Ejecución en orden ===")
    print(f"Raíz del proyecto: {PROJECT_ROOT}")

    ok_tests = run_tests()
    ok_consistency = run_consistency_validation()

    ok_scraping = True
    ok_ml = True
    if args.scraping_sample:
        ok_scraping = run_scraping_sample(max_pages=1)
    if args.ml_training:
        ok_ml = run_ml_training()

    print("\n=== Resumen final ===")
    summary = {
        "tests_ok": ok_tests,
        "consistency_ok": ok_consistency,
        "scraping_sample_ok": ok_scraping if args.scraping_sample else None,
        "ml_training_ok": ok_ml if args.ml_training else None,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    print("\nConsejos de ejecución adicional:")
    print("- MLflow UI local: venv\\Scripts\\mlflow.exe ui")
    print("- Dashboard: streamlit run src/comprarata_mlops/dashboard/main.py")
    print("- API ML: python -m src.comprarata_mlops.pipelines.api_ml.main")


if __name__ == "__main__":
    main()
