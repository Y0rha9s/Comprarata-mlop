"""
Validación de tablas de base de datos
CompraRata MLOps - Día 8
"""

import os
from datetime import datetime
from dotenv import load_dotenv
import pymysql
from pymysql.cursors import DictCursor

load_dotenv()

DB_CONFIG = {
    "host": os.getenv('DB_HOST', 'comprarata.cl'),
    "user": os.getenv('DB_USER'),
    "password": os.getenv('DB_PASSWORD'),
    "database": os.getenv('DB_NAME', 'comprar1_webscrapping'),
    "charset": "utf8mb4",
}

class DatabaseValidator:
    def __init__(self):
        self.connection = None
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "database": DB_CONFIG["database"],
            "tables_checked": [],
            "errors": [],
            "warnings": [],
            "summary": {},
        }

        self.expected_tables = {
            "analisis_estadisticas": ["id", "categoria", "promedio_precio"],
            "predicciones_precios": ["id", "producto_id", "precio_actual"],
            "comparacion_ipc": ["id", "producto_id", "variacion_ipc"],
            "ofertas_detectadas": ["id", "producto_id", "es_oferta"],
            "log_analisis": ["id", "tipo_analisis", "estado"],
        }

    def connect(self):
        try:
            self.connection = pymysql.connect(**DB_CONFIG)
            print(f"✅ Conectado a BD: {DB_CONFIG['database']}")
            return True
        except pymysql.Error as e:
            print(f"❌ Error: {str(e)}")
            return False

    def validate_all_tables(self):
        print("=" * 70)
        print("VALIDACIÓN DE TABLAS")
        print("=" * 70)

        if not self.connect():
            return False

        try:
            with self.connection.cursor() as cursor:
                for table_name in self.expected_tables.keys():
                    cursor.execute(f"SELECT COUNT(*) as count FROM {table_name}")
                    count = cursor.fetchone()["count"]
                    print(f"✅ {table_name}: {count} registros")
                    self.results["tables_checked"].append(
                        {"name": table_name, "count": count}
                    )

            print("\n✅ VALIDACIÓN COMPLETADA")
            return True
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return False
        finally:
            if self.connection:
                self.connection.close()


if __name__ == "__main__":
    validator = DatabaseValidator()
    validator.validate_all_tables()
