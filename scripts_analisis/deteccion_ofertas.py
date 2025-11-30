import sys
import time
from typing import Optional, Tuple

import pymysql
import requests

from .env_utils import get_env, load_db_config

# Configuración de conexión a BD (alineado con analisis_estadisticas.py)
DB_CONFIG = load_db_config(
    {
        "host": "comprarata.cl",
        "user": "comprar1_root",
        "password": "ROOTcomprar1",
        "database": "comprar1_webscrapping",
    }
)


SLACK_WEBHOOK_URL = get_env("SLACK_WEBHOOK_URL", "")


def notify_failure(message: str) -> None:
    """Notifica fallo vía Slack si hay webhook configurado."""
    if not SLACK_WEBHOOK_URL:
        return
    try:
        requests.post(SLACK_WEBHOOK_URL, json={"text": message}, timeout=5)
    except Exception:
        # No interrumpir el flujo por fallo de notificación
        pass


def log_ejecucion(conn, tipo_analisis: str, detalle: str, exitoso: bool) -> None:
    """Inserta un registro en log_analisis."""
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO log_analisis
                (fecha_ejecucion, tipo_analisis, detalles, exitoso)
                VALUES (NOW(), %s, %s, %s)
                """,
                (tipo_analisis, detalle[:500], int(exitoso)),
            )
        conn.commit()
    except Exception as e:
        # Si el log falla, continuar para no bloquear el análisis
        sys.stderr.write(f"[LOG] Error insertando log_analisis: {e}\n")


def _get_nombre_marca(cur, producto_id: int) -> Tuple[str, Optional[str]]:
    """Retorna nombre producto y marca a partir del id de producto_cantidad."""
    cur.execute(
        """
        SELECT p.detalle_producto, m.detalle_marca
        FROM producto_cantidad pc
        JOIN producto p ON pc.PRODUCTO_id_producto = p.id_producto
        LEFT JOIN marca m ON p.MARCA_id_marca = m.id_marca
        WHERE pc.id_producto_cantidad = %s
        """,
        (producto_id,),
    )
    row = cur.fetchone()
    if not row:
        return (f"Producto {producto_id}", None)
    return (row[0], row[1])


def _get_tienda(cur, tienda_id: int) -> str:
    cur.execute(
        "SELECT detalle_supermercado FROM supermercado WHERE id_supermercado = %s",
        (tienda_id,),
    )
    row = cur.fetchone()
    if not row:
        return f"Tienda {tienda_id}"
    return row[0]


def _get_precio_actual(cur, producto_id: int, tienda_id: int) -> Optional[float]:
    cur.execute(
        """
        SELECT pr.detalle_precio
        FROM producto_precio_supermercado_comuna ppsc
        JOIN precio pr ON pr.id_precio = ppsc.PRECIO_id_precio
        WHERE ppsc.PRODUCTO_CANTIDAD_id_producto_cantidad = %s
          AND ppsc.SUPERMERCADO_id_supermercado = %s
          AND pr.detalle_precio > 0
        ORDER BY ppsc.fecha_ingreso DESC
        LIMIT 1
        """,
        (producto_id, tienda_id),
    )
    row = cur.fetchone()
    return float(row[0]) if row else None


def _get_historial_30d(
    cur, producto_id: int, tienda_id: int
) -> Tuple[Optional[float], Optional[float]]:
    cur.execute(
        """
        SELECT AVG(pr.detalle_precio) AS avg_precio, MIN(pr.detalle_precio) AS min_precio
        FROM producto_precio_supermercado_comuna ppsc
        JOIN precio pr ON pr.id_precio = ppsc.PRECIO_id_precio
        WHERE ppsc.PRODUCTO_CANTIDAD_id_producto_cantidad = %s
          AND ppsc.SUPERMERCADO_id_supermercado = %s
          AND pr.detalle_precio > 0
          AND ppsc.fecha_ingreso >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """,
        (producto_id, tienda_id),
    )
    row = cur.fetchone()
    if not row:
        return (None, None)
    avg_precio = float(row[0]) if row[0] is not None else None
    min_precio = float(row[1]) if row[1] is not None else None
    return (avg_precio, min_precio)


def _nivel_oferta(descuento_porcentaje: float) -> str:
    if descuento_porcentaje >= 30:
        return "EXCELENTE"
    if descuento_porcentaje >= 20:
        return "BUENA"
    return "MODERADA"


def detectar_ofertas(min_descuento_porcentaje: float = 15.0) -> int:
    """
    Detecta ofertas por producto/tienda comparando precio actual versus promedio 30 días.
    Inserta en ofertas_detectadas y desactiva ofertas previas del mismo producto/tienda.
    Retorna cantidad de ofertas insertadas.
    """
    conn = pymysql.connect(**DB_CONFIG, cursorclass=pymysql.cursors.Cursor)
    insertados = 0
    try:
        with conn.cursor() as cur:
            # Pares producto/tienda con actividad reciente para acotar el universo
            cur.execute(
                """
                SELECT ppsc.PRODUCTO_CANTIDAD_id_producto_cantidad AS producto_id,
                       ppsc.SUPERMERCADO_id_supermercado AS tienda_id
                FROM producto_precio_supermercado_comuna ppsc
                WHERE ppsc.fecha_ingreso >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
                GROUP BY producto_id, tienda_id
                """
            )
            pares = cur.fetchall()

            for producto_id, tienda_id in pares:
                precio_actual = _get_precio_actual(cur, producto_id, tienda_id)
                if precio_actual is None or precio_actual <= 0:
                    continue

                avg_hist, min_hist = _get_historial_30d(cur, producto_id, tienda_id)
                if avg_hist is None or avg_hist <= 0:
                    continue

                descuento_pct = max(0.0, (avg_hist - precio_actual) / avg_hist * 100.0)
                if descuento_pct < min_descuento_porcentaje:
                    continue

                nombre_prod, marca = _get_nombre_marca(cur, producto_id)
                tienda = _get_tienda(cur, tienda_id)
                nivel = _nivel_oferta(descuento_pct)
                ahorro = max(0.0, avg_hist - precio_actual)

                # Desactivar ofertas activas previas del mismo producto/tienda
                cur.execute(
                    """
                    UPDATE ofertas_detectadas
                    SET activa = FALSE
                    WHERE producto_id = %s AND tienda = %s AND activa = TRUE
                    """,
                    (producto_id, tienda),
                )

                # Insertar nueva oferta
                cur.execute(
                    """
                    INSERT INTO ofertas_detectadas (
                        producto_id, nombre_producto, marca, tienda, categoria,
                        precio_actual, precio_promedio_historico, precio_minimo_historico,
                        descuento_porcentaje, ahorro_pesos, es_oferta, nivel_oferta,
                        fecha_deteccion, fecha_expiracion, activa
                    ) VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s, %s,
                        NOW(), NULL, TRUE
                    )
                    """,
                    (
                        producto_id,
                        nombre_prod,
                        marca,
                        tienda,
                        None,  # categoria opcional/indeterminada
                        precio_actual,
                        avg_hist,
                        min_hist,
                        descuento_pct,
                        ahorro,
                        True,
                        nivel,
                    ),
                )
                insertados += 1

        conn.commit()
        log_ejecucion(
            conn, "deteccion_ofertas", f"Ofertas insertadas: {insertados}", True
        )
        return insertados
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        msg = f"Fallo en deteccion_ofertas: {e}"
        sys.stderr.write(msg + "\n")
        notify_failure(msg)
        try:
            log_ejecucion(conn, "deteccion_ofertas", msg, False)
        except Exception:
            pass
        return 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    inicio = time.time()
    count = detectar_ofertas(min_descuento_porcentaje=15.0)
    dur = time.time() - inicio
    print(f"Ofertas detectadas/insertadas: {count} (duración: {dur:.1f}s)")
