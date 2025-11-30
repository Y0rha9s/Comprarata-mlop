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
    print("PRODUCTOS POR SUPERMERCADO")
    print("=" * 70)

    cursor.execute(
        """
        SELECT supermercado, COUNT(*) as total
        FROM productos
        GROUP BY supermercado
        ORDER BY total DESC
    """
    )
    tiendas = cursor.fetchall()

    for tienda in tiendas:
        print(f"  {tienda['supermercado']:<20}: {tienda['total']} productos")

    # Fecha última actualización
    print("\n" + "=" * 70)
    print("ACTUALIDAD DE DATOS")
    print("=" * 70)

    cursor.execute(
        """
        SELECT
            MIN(fecha_scraping) as primera_fecha,
            MAX(fecha_scraping) as ultima_fecha,
            COUNT(*) as total
        FROM productos
    """
    )
    fechas = cursor.fetchone()

    print(f"\n  Primera fecha:  {fechas['primera_fecha']}")
    print(f"  Última fecha:   {fechas['ultima_fecha']}")
    print(f"  Total productos: {fechas['total']}")

    # Calcular días desde última actualización
    from datetime import datetime

    if fechas["ultima_fecha"]:
        dias = (datetime.now() - fechas["ultima_fecha"]).days
        print(f"  Días sin actualizar: {dias} días")

        if dias > 7:
            print(f"\n  ⚠️ DATOS DESACTUALIZADOS (más de {dias} días)")
        else:
            print("\n  ✅ Datos relativamente recientes")

    conn.close()

except Exception as e:
    print(f"Error: {e}")

####
