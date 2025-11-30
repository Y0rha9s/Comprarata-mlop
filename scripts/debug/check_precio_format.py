import os
from dotenv import load_dotenv
import pymysql
from pymysql.cursors import DictCursor

load_dotenv()

def check_prices():
    conn = pymysql.connect(
        host=os.getenv('DB_HOST', 'comprarata.cl'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),
        database=os.getenv('DB_NAME', 'comprar1_webscrapping'),
        charset='utf8mb4',
        cursorclass=DictCursor
    )

    cursor = conn.cursor()

    print("=" * 60)
    print("DIAGNÓSTICO DE PRECIOS EN BD")
    print("=" * 60)

    # 1. Ver tipo de dato de la columna precio
    cursor.execute(
        """
        DESCRIBE productos
    """
    )

    print("\n📋 ESTRUCTURA DE LA TABLA:")
    for col in cursor.fetchall():
        if col["Field"] == "precio":
            print(f"  Campo: {col['Field']}")
            print(f"  Tipo: {col['Type']}")
            print(f"  Null: {col['Null']}")
            print(f"  Default: {col['Default']}")

    # 2. Ver ejemplos de precios
    cursor.execute(
        """
        SELECT nombre, supermercado, precio, fecha_scraping
        FROM productos
        ORDER BY fecha_scraping DESC
        LIMIT 10
    """
    )

    print("\n📦 ÚLTIMOS 10 PRODUCTOS:")
    for row in cursor.fetchall():
        print(
            f"  {row['supermercado']:15} | {row['nombre']:30} | Precio: '{row['precio']}' (tipo: {type(row['precio']).__name__})"
        )

    # 3. Contar precios que SÍ son numéricos
    cursor.execute(
        """
        SELECT COUNT(*) as total
        FROM productos
        WHERE precio REGEXP '^[0-9]+$'
    """
    )
    numeric_count = cursor.fetchone()["total"]

    # 4. Total de productos
    cursor.execute("SELECT COUNT(*) as total FROM productos")
    total = cursor.fetchone()["total"]

    print("\n📊 RESUMEN:")
    print(f"  Total productos: {total}")
    print(f"  Precios numéricos: {numeric_count}")
    print(f"  Precios NO numéricos: {total - numeric_count}")

    # 5. Ver precios que NO son numéricos
    cursor.execute(
        """
        SELECT DISTINCT precio
        FROM productos
        WHERE precio NOT REGEXP '^[0-9]+$'
        LIMIT 20
    """
    )

    print("\n⚠️ EJEMPLOS DE PRECIOS NO NUMÉRICOS:")
    for row in cursor.fetchall():
        print(f"  '{row['precio']}'")

    conn.close()


if __name__ == "__main__":
    check_prices()
