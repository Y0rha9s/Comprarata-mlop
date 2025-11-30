import pymysql

DB_CONFIG = {
    "host": "comprarata.cl",
    "user": "comprar1_admin",
    "password": "Tr@vian5824693170",
    "database": "comprar1_webscrapping",
    "charset": "utf8mb4",
}

try:
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()

    print("=" * 50)
    print("TABLAS EN LA BASE DE DATOS")
    print("=" * 50)

    for i, table in enumerate(tables, 1):
        table_name = table[0]
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        print(f"{i}. {table_name:<35} ({count} registros)")

    print("=" * 50)

    conn.close()
except Exception as e:
    print(f"Error: {e}")
