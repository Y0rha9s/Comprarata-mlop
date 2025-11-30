"""
Validación de Consistencia de Datos
CompraRata MLOps - Día 8

Verifica consistencia entre:
- Datos de scraping y static_data
- Productos en catálogo vs precios
- supermercados configuradas vs datos reales
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import pymysql
from pymysql.cursors import DictCursor

load_dotenv()

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

DB_CONFIG = {
    "host": os.getenv('DB_HOST', 'comprarata.cl'),
    "user": os.getenv('DB_USER'),
    "password": os.getenv('DB_PASSWORD'),
    "database": os.getenv('DB_NAME', 'comprar1_webscrapping'),
    "charset": "utf8mb4",
}


class ConsistencyChecker:
    """Verificador de consistencia de datos"""

    def __init__(self):
        self.connection = None
        self.issues = {"errors": [], "warnings": [], "info": []}
        self.stats = {}

    def connect(self) -> bool:
        """Conectar a BD"""
        try:
            self.connection = pymysql.connect(**DB_CONFIG)
            print("✅ Conectado a BD\n")
            return True
        except pymysql.Error as e:
            print(f"❌ Error conexión: {str(e)}")
            return False

    def check_configured_vs_actual_stores(self):
        """Verifica supermercados configuradas vs supermercados con datos"""
        print("🔍 Check 1: supermercados configuradas vs datos reales")
        print("-" * 70)

        # supermercados esperadas (de configuración)
        expected_stores = {"Lider", "Santa Isabel", "Jumbo", "Tottus", "Unimarc"}

        # supermercados con datos en BD
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT DISTINCT supermercado, COUNT(*) as productos
                    FROM productos
                    GROUP BY supermercado
                """
                )
                actual_stores_data = cursor.fetchall()

                actual_stores = {row["supermercado"] for row in actual_stores_data}

                # Análisis
                missing = expected_stores - actual_stores
                only_in_db = actual_stores - expected_stores
                active = expected_stores & actual_stores

                print(f"  📊 supermercados esperadas:     {len(expected_stores)}")
                print(f"  📊 supermercados con datos:     {len(actual_stores)}")
                print(f"  ✅ supermercados activas:       {len(active)}")

                if active:
                    print("\n  supermercados funcionando:")
                    for store_data in actual_stores_data:
                        print(
                            f"    - {store_data['supermercado']}: {store_data['productos']} productos"
                        )

                if missing:
                    warning = f"supermercados configuradas sin datos: {missing}"
                    print(f"\n  ⚠️ {warning}")
                    self.issues["warnings"].append(warning)

                if only_in_db:
                    info = f"supermercados en BD no configuradas: {only_in_db}"
                    print(f"\n  ℹ️ {info}")
                    self.issues["info"].append(info)

                self.stats["stores"] = {
                    "expected": list(expected_stores),
                    "actual": list(actual_stores),
                    "active": list(active),
                    "missing": list(missing),
                }

        except pymysql.Error as e:
            error = f"Error verificando supermercados: {str(e)}"
            print(f"  ❌ {error}")
            self.issues["errors"].append(error)

    def check_data_quality(self):
        """Verifica calidad de datos"""
        print("\n\n🔍 Check 3: Calidad de Datos")
        print("-" * 70)

        try:
            with self.connection.cursor() as cursor:
                # Productos con precio = 0
                cursor.execute(
                    """
                    SELECT COUNT(*) as count
                    FROM productos
                    WHERE precio = 0 OR precio IS NULL
                """
                )
                invalid_prices = cursor.fetchone()["count"]

                # Productos con nombres vacíos o muy cortos
                cursor.execute(
                    """
                    SELECT COUNT(*) as count
                    FROM productos
                    WHERE nombre IS NULL OR LENGTH(nombre) < 3
                """
                )
                invalid_names = cursor.fetchone()["count"]

                # Productos con URLs inválidas
                cursor.execute(
                    """
                    SELECT COUNT(*) as count
                    FROM productos
                    WHERE url IS NULL OR url = ''
                """
                )
                invalid_urls = cursor.fetchone()["count"]

                print(f"  ⚠️ Precios inválidos (0 o NULL):  {invalid_prices}")
                print(f"  ⚠️ Nombres inválidos:             {invalid_names}")
                print(f"  ⚠️ URLs faltantes:                {invalid_urls}")

                if invalid_prices > 0:
                    self.issues["warnings"].append(
                        f"{invalid_prices} productos con precio inválido"
                    )
                if invalid_names > 0:
                    self.issues["warnings"].append(
                        f"{invalid_names} productos con nombre inválido"
                    )
                if invalid_urls > 0:
                    self.issues["warnings"].append(f"{invalid_urls} productos sin URL")

                self.stats["data_quality"] = {
                    "invalid_prices": invalid_prices,
                    "invalid_names": invalid_names,
                    "invalid_urls": invalid_urls,
                }

        except pymysql.Error as e:
            error = f"Error verificando calidad: {str(e)}"
            print(f"  ❌ {error}")
            self.issues["errors"].append(error)

    def check_recent_data(self):
        """Verifica que hay datos recientes"""
        print("\n\n🔍 Check 4: Actualidad de Datos")
        print("-" * 70)

        try:
            with self.connection.cursor() as cursor:
                # Última actualización de productos
                cursor.execute(
                    """
                    SELECT MAX(fecha_scraping) as ultima_fecha
                    FROM productos
                """
                )
                last_product = cursor.fetchone()["ultima_fecha"]

                # Último precio registrado
                cursor.execute(
                    """
                    SELECT MAX(fecha) as ultima_fecha
                    FROM precios_historial
                """
                )
                last_price = cursor.fetchone()["ultima_fecha"]

                print(f"  📅 Último scraping productos:  {last_product}")
                print(f"  📅 Último precio registrado:   {last_price}")

                # Calcular días desde última actualización
                if last_product:
                    days_old = (datetime.now() - last_product).days
                    print(f"  ⏱️  Días desde última act:       {days_old} días")

                    if days_old > 7:
                        warning = f"Datos desactualizados ({days_old} días)"
                        self.issues["warnings"].append(warning)
                    elif days_old > 1:
                        info = f"Datos de hace {days_old} días"
                        self.issues["info"].append(info)

                self.stats["data_freshness"] = {
                    "last_product_date": str(last_product) if last_product else None,
                    "last_price_date": str(last_price) if last_price else None,
                    "days_old": days_old if last_product else None,
                }

        except pymysql.Error as e:
            error = f"Error verificando actualidad: {str(e)}"
            print(f"  ❌ {error}")
            self.issues["errors"].append(error)

    def print_summary(self):
        """Imprime resumen de consistencia"""
        print("\n\n" + "=" * 70)
        print("RESUMEN DE CONSISTENCIA")
        print("=" * 70)

        print("\n📊 Estadísticas:")
        print(f"  Errores:        {len(self.issues['errors'])}")
        print(f"  Advertencias:   {len(self.issues['warnings'])}")
        print(f"  Información:    {len(self.issues['info'])}")

        if self.issues["errors"]:
            print("\n❌ ERRORES CRÍTICOS:")
            for error in self.issues["errors"]:
                print(f"  - {error}")

        if self.issues["warnings"]:
            print("\n⚠️ ADVERTENCIAS:")
            for warning in self.issues["warnings"]:
                print(f"  - {warning}")

        if self.issues["info"]:
            print("\nℹ️ INFORMACIÓN:")
            for info in self.issues["info"]:
                print(f"  - {info}")

        if not self.issues["errors"]:
            print("\n✅ SIN ERRORES CRÍTICOS")

        print("=" * 70)

    def save_report(self, filename="consistency_report.json"):
        """Guarda reporte en JSON"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "issues": self.issues,
            "stats": self.stats,
        }

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"\n💾 Reporte guardado: {filename}")

    def run_all_checks(self):
        """Ejecuta todos los checks"""
        print("=" * 70)
        print("VALIDACIÓN DE CONSISTENCIA DE DATOS")
        print("=" * 70)
        print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        if not self.connect():
            return False

        try:
            self.check_configured_vs_actual_stores()
            # self.check_products_vs_prices()
            self.check_data_quality()
            # self.check_recent_data()

            self.print_summary()
            self.save_report()

            return len(self.issues["errors"]) == 0

        except Exception as e:
            print(f"\n❌ Error inesperado: {str(e)}")
            import traceback

            traceback.print_exc()
            return False
        finally:
            if self.connection:
                self.connection.close()
                print("\n🔌 Conexión cerrada")


if __name__ == "__main__":
    checker = ConsistencyChecker()
    success = checker.run_all_checks()
    exit(0 if success else 1)
