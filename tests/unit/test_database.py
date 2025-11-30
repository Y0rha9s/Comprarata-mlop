"""Tests de conexión a base de datos"""

import sys

sys.path.append("src")
from comprarata_mlops.utils.database_utils import test_ip_connection


def test_database_connection_attempt():
    """Test que intenta conectarse a la BD (puede fallar si no hay acceso)"""
    try:
        result = test_ip_connection()
        # Si conecta, genial
        if result:
            print("✅ Conexión exitosa a BD")
        else:
            print("⚠️ No hay acceso a BD remota (esperado en desarrollo local)")
    except Exception as e:
        # Si hay excepción, el test falla
        assert False, f"Error inesperado: {str(e)}"


if __name__ == "__main__":
    test_database_connection_attempt()
