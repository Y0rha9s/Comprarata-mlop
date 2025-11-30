import os
from dotenv import load_dotenv
import pymysql

load_dotenv()

def get_db_connection():
    """Crear conexión a base de datos usando variables de entorno"""
    try:
        conn = pymysql.connect(
            host=os.getenv('DB_HOST', 'comprarata.cl'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            database=os.getenv('DB_NAME', 'comprar1_webscrapping'),
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        return conn
    except Exception as e:
        print(f"Error conectando a BD: {e}")
        return None


if __name__ == "__main__":
    test_ip_connection()
    print("\n✅ Test de conexión completado")
