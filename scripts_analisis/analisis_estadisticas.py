"""
Script para generar estadísticas por categoría
Analiza precios y guarda en tabla analisis_estadisticas
"""

import statistics
from datetime import datetime

import pymysql

from .env_utils import load_db_config

DB_CONFIG = load_db_config(
    {
        "host": "comprarata.cl",
        "user": "comprar1_admin",
        "password": "Tr@vian5824693170",
        "database": "comprar1_webscrapping",
        "cursorclass": pymysql.cursors.DictCursor,
    }
)


def log_ejecucion(tipo, procesados, insertados, errores, tiempo, estado, mensaje=""):
    """Registrar ejecución en log_analisis"""
    try:
        connection = pymysql.connect(**DB_CONFIG)
        with connection.cursor() as cursor:
            sql = """
                INSERT INTO log_analisis
                (tipo_analisis, registros_procesados, registros_insertados,
                 errores, tiempo_ejecucion, estado, mensaje)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                sql, (tipo, procesados, insertados, errores, tiempo, estado, mensaje)
            )
            connection.commit()
    except Exception as e:
        print(f"Error guardando log: {e}")
    finally:
        if connection:
            connection.close()


def analizar_estadisticas_categorias():
    """Analizar precios por categoría y guardar estadísticas"""

    print("=" * 60)
    print("ANÁLISIS DE ESTADÍSTICAS POR CATEGORÍA")
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60 + "\n")

    inicio = datetime.now()
    categorias_procesadas = 0
    registros_insertados = 0
    errores = 0

    try:
        connection = pymysql.connect(**DB_CONFIG)
        print("✅ Conectado a BD\n")

        with connection.cursor() as cursor:

            # Obtener categorías únicas
            cursor.execute(
                """
                SELECT DISTINCT c.detalle_categoria as categoria
                FROM categoria c
                JOIN producto p ON p.id_marca = p.id_marca
                WHERE c.detalle_categoria IS NOT NULL
            """
            )

            categorias = cursor.fetchall()
            print(f"📊 Categorías encontradas: {len(categorias)}\n")

            for cat in categorias:
                categoria = cat["categoria"]
                categorias_procesadas += 1

                try:
                    print(
                        f"[{categorias_procesadas}/{len(categorias)}] Analizando: {categoria}...",
                        end=" ",
                    )

                    # Obtener precios de la categoría (últimos 30 días)
                    cursor.execute(
                        """
                        SELECT
                            pr.detalle_precio as precio,
                            ppsc.fecha_ingreso
                        FROM producto_precio_supermercado_comuna ppsc
                        JOIN precio pr ON ppsc.PRECIO_id_precio = pr.id_precio
                        JOIN producto_cantidad pc ON ppsc.PRODUCTO_CANTIDAD_id_producto_cantidad = pc.id_producto_cantidad
                        JOIN producto p ON pc.PRODUCTO_id_producto = p.id_producto
                        JOIN categoria c ON p.id_marca = p.id_marca
                        WHERE c.detalle_categoria = %s
                        AND ppsc.fecha_ingreso >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
                        AND pr.detalle_precio > 0
                    """,
                        (categoria,),
                    )

                    precios_data = cursor.fetchall()

                    if not precios_data or len(precios_data) < 3:
                        print("⚠️ Datos insuficientes")
                        continue

                    # Calcular estadísticas
                    precios = [float(p["precio"]) for p in precios_data]

                    promedio = statistics.mean(precios)
                    precio_min = min(precios)
                    precio_max = max(precios)
                    total_productos = len(precios)
                    desviacion = statistics.stdev(precios) if len(precios) > 1 else 0

                    # Calcular variación mensual (comparar con mes anterior)
                    cursor.execute(
                        """
                        SELECT AVG(pr.detalle_precio) as promedio_anterior
                        FROM producto_precio_supermercado_comuna ppsc
                        JOIN precio pr ON ppsc.PRECIO_id_precio = pr.id_precio
                        JOIN producto_cantidad pc ON ppsc.PRODUCTO_CANTIDAD_id_producto_cantidad = pc.id_producto_cantidad
                        JOIN producto p ON pc.PRODUCTO_id_producto = p.id_producto
                        JOIN categoria c ON p.id_marca = p.id_marca
                        WHERE c.detalle_categoria = %s
                        AND ppsc.fecha_ingreso BETWEEN DATE_SUB(CURDATE(), INTERVAL 60 DAY)
                                                  AND DATE_SUB(CURDATE(), INTERVAL 30 DAY)
                        AND pr.detalle_precio > 0
                    """,
                        (categoria,),
                    )

                    resultado_anterior = cursor.fetchone()
                    promedio_anterior = (
                        float(resultado_anterior["promedio_anterior"])
                        if resultado_anterior
                        and resultado_anterior["promedio_anterior"]
                        else promedio
                    )

                    variacion_mensual = (
                        ((promedio - promedio_anterior) / promedio_anterior * 100)
                        if promedio_anterior > 0
                        else 0
                    )

                    # Insertar o actualizar en tabla analisis_estadisticas
                    cursor.execute(
                        """
                        INSERT INTO analisis_estadisticas
                        (categoria, promedio_precio, precio_min, precio_max,
                         total_productos, variacion_mensual, desviacion_estandar, fecha_analisis)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                    """,
                        (
                            categoria,
                            promedio,
                            precio_min,
                            precio_max,
                            total_productos,
                            variacion_mensual,
                            desviacion,
                        ),
                    )

                    connection.commit()
                    registros_insertados += 1

                    print(
                        f"✅ (Promedio: ${promedio:.0f}, Var: {variacion_mensual:+.1f}%)"
                    )

                except Exception as e:
                    print(f"❌ Error: {e}")
                    errores += 1

            print("\n" + "=" * 60)
            print("RESUMEN")
            print("=" * 60)
            print(f"Categorías procesadas: {categorias_procesadas}")
            print(f"Registros insertados: {registros_insertados}")
            print(f"Errores: {errores}")
            print("=" * 60 + "\n")

    except Exception as e:
        print(f"\n❌ Error general: {e}")
        errores += 1

    finally:
        if connection:
            connection.close()

        # Guardar log
        tiempo = int((datetime.now() - inicio).total_seconds())
        estado = (
            "exitoso"
            if errores == 0
            else "parcial" if registros_insertados > 0 else "fallido"
        )
        log_ejecucion(
            "estadisticas",
            categorias_procesadas,
            registros_insertados,
            errores,
            tiempo,
            estado,
            f"Análisis de {categorias_procesadas} categorías",
        )


if __name__ == "__main__":
    analizar_estadisticas_categorias()
