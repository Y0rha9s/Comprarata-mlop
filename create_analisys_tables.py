"""
Script para crear tablas de análisis en la BD de producción
Ejecuta el archivo sql/tablas_analisis.sql
"""

import os
from datetime import datetime

import pymysql

# Configuración de BD (del ETL)
DB_CONFIG = {
    "host": "comprarata.cl",
    "user": "comprar1_admin",
    "password": "Tr@vian5824693170",
    "database": "comprar1_webscrapping",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}


def crear_tablas():
    """Crear tablas de análisis desde archivo SQL"""

    print("=" * 60)
    print("CREACIÓN DE TABLAS DE ANÁLISIS")
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Leer archivo SQL
    sql_file = "sql/tablas_analisis.sql"

    if not os.path.exists(sql_file):
        print(f"❌ Error: No se encuentra el archivo {sql_file}")
        return False

    print(f"\n📄 Leyendo archivo: {sql_file}")

    with open(sql_file, "r", encoding="utf-8") as f:
        sql_content = f.read()

    # Separar por CREATE TABLE
    statements = sql_content.split("CREATE TABLE")
    statements = [
        "CREATE TABLE" + stmt for stmt in statements[1:]
    ]  # Saltar el primero vacío

    print(f"✅ {len(statements)} tablas a crear\n")

    # Conectar a BD
    try:
        connection = pymysql.connect(**DB_CONFIG)
        print(f"✅ Conectado a BD: {DB_CONFIG['database']}\n")

        with connection.cursor() as cursor:
            tablas_creadas = []

            for i, statement in enumerate(statements, 1):
                # Extraer nombre de tabla
                nombre_tabla = statement.split("IF NOT EXISTS")[1].split("(")[0].strip()

                try:
                    print(
                        f"[{i}/{len(statements)}] Creando tabla: {nombre_tabla}...",
                        end=" ",
                    )
                    cursor.execute(statement)
                    connection.commit()
                    print("✅")
                    tablas_creadas.append(nombre_tabla)

                except pymysql.Error as e:
                    if "already exists" in str(e).lower():
                        print("⚠️ Ya existe")
                    else:
                        print(f"❌ Error: {e}")

            print("\n" + "=" * 60)
            print("VERIFICACIÓN DE TABLAS")
            print("=" * 60 + "\n")

            # Verificar que las tablas existen
            cursor.execute("SHOW TABLES")
            tablas_existentes = [row[list(row.keys())[0]] for row in cursor.fetchall()]

            tablas_esperadas = [
                "analisis_estadisticas",
                "predicciones_precios",
                "comparacion_ipc",
                "ofertas_detectadas",
                "log_analisis",
            ]

            print("Estado de las tablas:\n")
            for tabla in tablas_esperadas:
                if tabla in tablas_existentes:
                    # Contar registros
                    cursor.execute(f"SELECT COUNT(*) as total FROM {tabla}")
                    count = cursor.fetchone()["total"]
                    print(f"✅ {tabla:<30} ({count} registros)")
                else:
                    print(f"❌ {tabla:<30} (NO EXISTE)")

            print("\n" + "=" * 60)
            print("RESUMEN")
            print("=" * 60)
            print(f"Tablas creadas exitosamente: {len(tablas_creadas)}")
            print(
                f"Tablas verificadas: {len([t for t in tablas_esperadas if t in tablas_existentes])}/5"
            )
            print("=" * 60 + "\n")

            return True

    except pymysql.Error as e:
        print(f"\n❌ Error de conexión a BD: {e}")
        return False

    finally:
        if connection:
            connection.close()
            print("🔌 Conexión cerrada")


def mostrar_estructura_tabla(nombre_tabla):
    """Mostrar estructura de una tabla específica"""

    try:
        connection = pymysql.connect(**DB_CONFIG)

        with connection.cursor() as cursor:
            cursor.execute(f"DESCRIBE {nombre_tabla}")
            columnas = cursor.fetchall()

            print(f"\n📋 Estructura de {nombre_tabla}:")
            print("-" * 80)
            print(f"{'Campo':<25} {'Tipo':<20} {'Null':<5} {'Key':<5} {'Default':<15}")
            print("-" * 80)

            for col in columnas:
                print(
                    f"{col['Field']:<25} {col['Type']:<20} {col['Null']:<5} {col['Key']:<5} {str(col['Default']):<15}"
                )

            print("-" * 80)

    except pymysql.Error as e:
        print(f"❌ Error: {e}")
    finally:
        if connection:
            connection.close()


if __name__ == "__main__":

    # Crear tablas
    exito = crear_tablas()

    if exito:
        print("\n¿Deseas ver la estructura de alguna tabla? (s/n): ", end="")
        respuesta = input().lower()

        if respuesta == "s":
            print("\nTablas disponibles:")
            print("1. analisis_estadisticas")
            print("2. predicciones_precios")
            print("3. comparacion_ipc")
            print("4. ofertas_detectadas")
            print("5. log_analisis")

            print("\nIngresa el número (1-5): ", end="")
            opcion = input()

            tablas = [
                "analisis_estadisticas",
                "predicciones_precios",
                "comparacion_ipc",
                "ofertas_detectadas",
                "log_analisis",
            ]

            if opcion.isdigit() and 1 <= int(opcion) <= 5:
                mostrar_estructura_tabla(tablas[int(opcion) - 1])
