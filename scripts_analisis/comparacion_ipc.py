"""
Script de comparación de variación de precios vs IPC.
Calcula variación por producto (últimos 30 días vs mes anterior) e inserta en comparacion_ipc.
IPC se obtiene desde variables de entorno: IPC_MES_ACTUAL, IPC_MES_ANTERIOR.
"""

import pymysql

from .env_utils import load_db_config, load_ipc_values

DB_CONFIG = load_db_config(
    {
        "host": "comprarata.cl",
        "user": "comprar1_admin",
        "password": "Tr@vian5824693170",
        "database": "comprar1_webscrapping",
    }
)


def comparar_ipc_por_producto(limit: int = 1000) -> int:
    ipc_vals = load_ipc_values()
    ipc_actual = ipc_vals["ipc_mes_actual"]
    ipc_anterior = ipc_vals["ipc_mes_anterior"]
    variacion_ipc = (ipc_actual - ipc_anterior) if ipc_anterior != 0 else 0.0

    insertados = 0
    conn = pymysql.connect(**DB_CONFIG, cursorclass=pymysql.cursors.DictCursor)
    try:
        with conn.cursor() as cur:
            # Seleccionar productos con actividad en últimos 60 días para cálculo
            cur.execute(
                """
                SELECT pc.id_producto_cantidad AS producto_id,
                       p.detalle_producto AS nombre_producto,
                       c.detalle_categoria AS categoria
                FROM producto_precio_supermercado_comuna ppsc
                JOIN producto_cantidad pc ON ppsc.PRODUCTO_CANTIDAD_id_producto_cantidad = pc.id_producto_cantidad
                JOIN producto p ON pc.PRODUCTO_id_producto = p.id_producto
                LEFT JOIN categoria c ON p.id_marca = p.id_marca
                WHERE ppsc.fecha_ingreso >= DATE_SUB(CURDATE(), INTERVAL 60 DAY)
                GROUP BY producto_id
                LIMIT %s
                """,
                (limit,),
            )
            productos = cur.fetchall()

            for prod in productos:
                pid = prod["producto_id"]
                nombre = prod.get("nombre_producto")
                categoria = prod.get("categoria")

                # Precio actual (últimos 30 días)
                cur.execute(
                    """
                    SELECT AVG(pr.detalle_precio) AS precio_actual
                    FROM producto_precio_supermercado_comuna ppsc
                    JOIN precio pr ON pr.id_precio = ppsc.PRECIO_id_precio
                    WHERE ppsc.PRODUCTO_CANTIDAD_id_producto_cantidad = %s
                      AND pr.detalle_precio > 0
                      AND ppsc.fecha_ingreso >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
                    """,
                    (pid,),
                )
                row_act = cur.fetchone()
                precio_actual = (
                    float(row_act["precio_actual"])
                    if row_act and row_act["precio_actual"]
                    else None
                )

                # Precio mes anterior (30–60 días)
                cur.execute(
                    """
                    SELECT AVG(pr.detalle_precio) AS precio_anterior
                    FROM producto_precio_supermercado_comuna ppsc
                    JOIN precio pr ON pr.id_precio = ppsc.PRECIO_id_precio
                    WHERE ppsc.PRODUCTO_CANTIDAD_id_producto_cantidad = %s
                      AND pr.detalle_precio > 0
                      AND ppsc.fecha_ingreso BETWEEN DATE_SUB(CURDATE(), INTERVAL 60 DAY)
                                                AND DATE_SUB(CURDATE(), INTERVAL 30 DAY)
                    """,
                    (pid,),
                )
                row_ant = cur.fetchone()
                precio_anterior = (
                    float(row_ant["precio_anterior"])
                    if row_ant and row_ant["precio_anterior"]
                    else None
                )

                if (
                    precio_actual is None
                    or precio_anterior is None
                    or precio_anterior <= 0
                ):
                    continue

                variacion_producto = (
                    (precio_actual - precio_anterior) / precio_anterior * 100.0
                )
                diferencia = variacion_producto - (
                    variacion_ipc if ipc_anterior != 0 else 0.0
                )
                sobre_ipc = variacion_producto > variacion_ipc

                # Insertar registro
                cur.execute(
                    """
                    INSERT INTO comparacion_ipc (
                        producto_id, nombre_producto, categoria, precio_actual, precio_mes_anterior,
                        variacion_producto, ipc_mes_actual, ipc_mes_anterior, variacion_ipc,
                        diferencia, sobre_ipc, fecha_analisis
                    ) VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, NOW()
                    )
                    """,
                    (
                        str(pid),
                        nombre,
                        categoria,
                        precio_actual,
                        precio_anterior,
                        variacion_producto,
                        ipc_actual,
                        ipc_anterior,
                        variacion_ipc,
                        diferencia,
                        bool(sobre_ipc),
                    ),
                )
                insertados += 1

        conn.commit()
        return insertados
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    count = comparar_ipc_por_producto(limit=1000)
    print(f"Registros comparacion_ipc insertados: {count}")
