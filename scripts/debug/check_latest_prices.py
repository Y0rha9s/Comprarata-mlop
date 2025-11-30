import os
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


def main():
    conn = pymysql.connect(**DB_CONFIG)
    cur = conn.cursor()

    print("== Fechas disponibles (TOP 10 recientes) ==")
    cur.execute(
        """
        SELECT DATE(fecha_scraping) AS fecha, COUNT(*) AS total
        FROM productos
        WHERE precio > 0
        GROUP BY DATE(fecha_scraping)
        ORDER BY fecha DESC
        LIMIT 10
        """
    )
    for row in cur.fetchall():
        print(f"{row['fecha']}: {row['total']} productos")

    print("\n== Conteo por supermercado en la última fecha exacta ==")
    cur.execute(
        "SELECT MAX(fecha_scraping) AS last_date FROM productos WHERE precio > 0"
    )
    last = cur.fetchone()["last_date"]
    print(f"Última fecha exacta: {last}")
    cur.execute(
        """
        SELECT supermercado, COUNT(*) AS total
        FROM productos
        WHERE precio > 0 AND fecha_scraping = %s
        GROUP BY supermercado
        ORDER BY total DESC
        """,
        (last,),
    )
    rows = cur.fetchall()
    if rows:
        for r in rows:
            print(f"  {r['supermercado']}: {r['total']}")
    else:
        print("  (sin filas en la fecha exacta)")

    print("\n== Conteo por supermercado en ventana de 24 horas ==")
    cur.execute(
        "SELECT MAX(fecha_scraping) AS last_date FROM productos WHERE precio > 0"
    )
    last = cur.fetchone()["last_date"]
    cur.execute(
        """
        SELECT supermercado, COUNT(*) AS total
        FROM productos
        WHERE precio > 0 AND fecha_scraping >= DATE_SUB(%s, INTERVAL 1 DAY)
        GROUP BY supermercado
        ORDER BY total DESC
        """,
        (last,),
    )
    for r in cur.fetchall():
        print(f"  {r['supermercado']}: {r['total']}")

    conn.close()


if __name__ == "__main__":
    main()
