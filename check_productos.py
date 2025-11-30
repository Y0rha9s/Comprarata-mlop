import pymysql

DB_CONFIG = {
    "host": "comprarata.cl",
    "user": "comprar1_admin",
    "password": "Tr@vian5824693170",
    "database": "comprar1_webscrapping",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

try:
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    print("=" * 70)
    print("ESTRUCTURA TABLA: productos")
    print("=" * 70)

    cursor.execute("DESCRIBE productos")
    columns = cursor.fetchall()

    print(f"\n{'Columna':<25} {'Tipo':<20} {'Null':<5} {'Key':<5}")
    print("-" * 70)
    for col in columns:
        print(f"{col['Field']:<25} {col['Type']:<20} {col['Null']:<5} {col['Key']:<5}")

    print("\n" + "=" * 70)
    print("MUESTRA DE DATOS (primeros 3 productos)")
    print("=" * 70)

    cursor.execute("SELECT * FROM productos LIMIT 3")
    productos = cursor.fetchall()

    for i, prod in enumerate(productos, 1):
        print(f"\nProducto {i}:")
        for key, value in prod.items():
            if value is not None:
                value_str = str(value)[:50]
                print(f"  {key:<20}: {value_str}")

    # Estadísticas por tienda
    print("\n" + "=" * 70)
    print("PRODUCTOS POR TIENDA")
    print("=" * 70)

    cursor.execute(
        """
        SELECT tienda, COUNT(*) as total
        FROM productos
        GROUP BY tienda
        ORDER BY total DESC
    """
    )
    tiendas = cursor.fetchall()

    for tienda in tiendas:
        print(f"  {tienda['tienda']:<20}: {tienda['total']} productos")

    conn.close()

except Exception as e:
    print(f"Error: {e}")
