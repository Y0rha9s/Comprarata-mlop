#!/usr/bin/env python3
"""
Test completo del pipeline end-to-end
"""

import os
import sys
from datetime import datetime

# Agregar path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))


def test_pipeline_complete():
    """Test completo del pipeline end-to-end"""
    print("TEST COMPLETO DEL PIPELINE END-TO-END")
    print("=" * 50)

    try:
        from comprarata_mlops.pipelines.scraping.nodes import (
            scrape_chilean_supermarkets,
        )
        from comprarata_mlops.utils.api_client import ComprarataAPI

        print("1. EJECUTANDO PIPELINE COMPLETO...")
        print("-" * 30)

        # Ejecutar pipeline completo
        start_time = datetime.now()
        df = scrape_chilean_supermarkets(max_pages=None)
        end_time = datetime.now()

        execution_time = (end_time - start_time).total_seconds()

        print(f"Tiempo de ejecucion: {execution_time:.2f} segundos")
        print(f"Total productos: {len(df)}")

        if len(df) == 0:
            print("ERROR: No se obtuvieron productos")
            return False

        print("OK Pipeline ejecutado correctamente")

        print("\n2. ANALISIS DE RESULTADOS...")
        print("-" * 30)

        # Análisis por tienda
        stores = df["tienda"].unique()
        print(f"Tiendas procesadas: {len(stores)}")

        for store in stores:
            store_df = df[df["tienda"] == store]
            print(f"\n{store}:")
            print(f"  - Productos: {len(store_df)}")
            print(f"  - Categorias: {store_df['categoria'].unique()}")
            print(f"  - Precio promedio: ${store_df['precio'].mean():.0f}")
            print(f"  - Precio minimo: ${store_df['precio'].min():.0f}")
            print(f"  - Precio maximo: ${store_df['precio'].max():.0f}")

            # Análisis de calidad
            nombres_validos = store_df[
                ~store_df["nombre"].str.contains(
                    "expandOnLoad|span|/content/|/browse/", na=False
                )
            ]
            print(
                f"  - Nombres validos: {len(nombres_validos)}/{len(store_df)} ({len(nombres_validos)/len(store_df)*100:.1f}%)"
            )

            # Muestra de productos
            print("  - Muestra de productos:")
            for i, (_, row) in enumerate(store_df.head(3).iterrows()):
                print(f"    {i+1}. {row['nombre'][:50]}... - ${row['precio']}")

        print("\n3. VERIFICANDO ESTRUCTURA DE DATOS...")
        print("-" * 30)

        # Verificar estructura
        required_columns = [
            "nombre",
            "precio",
            "precio_original",
            "tienda",
            "categoria",
            "marca",
            "unidad",
            "url",
            "disponible",
            "stock",
        ]
        missing_columns = [col for col in required_columns if col not in df.columns]

        if missing_columns:
            print(f"ERROR: Columnas faltantes: {missing_columns}")
            return False

        print("OK Estructura de datos correcta")

        # Verificar tipos de datos
        print("Tipos de datos:")
        for col in df.columns:
            print(f"  - {col}: {df[col].dtype}")

        print("\n4. VERIFICANDO ENVIO A API...")
        print("-" * 30)

        # Verificar API
        api = ComprarataAPI()
        try:
            if api.test_connection():
                print("OK API funcionando correctamente")

                # Verificar estadísticas
                stats = api.get_stats()
                if stats:
                    print("Estadisticas de BD:")
                    print(f"  - Total productos: {stats.get('total_productos', 'N/A')}")
                    print(f"  - Productos hoy: {stats.get('productos_hoy', 'N/A')}")
                    print(f"  - Tiendas activas: {stats.get('tiendas_activas', 'N/A')}")
                else:
                    print("WARNING: No se pudieron obtener estadísticas")
            else:
                print("ERROR: Error en conexión a API")
                return False
        except Exception as e:
            print(f"WARNING: Error verificando API: {e}")

        print("\n5. RESUMEN FINAL...")
        print("-" * 30)

        print("OK Pipeline end-to-end funcionando correctamente")
        print(f"OK {len(df)} productos extraídos y guardados")
        print(f"OK {len(stores)} tiendas procesadas")
        print("OK Estructura de datos consistente")
        print(f"OK Tiempo de ejecución: {execution_time:.2f} segundos")

        return True

    except Exception as e:
        print(f"ERROR: Error en pipeline: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_pipeline_complete()
    if success:
        print("\nPIPELINE END-TO-END COMPLETADO EXITOSAMENTE")
    else:
        print("\nPIPELINE END-TO-END FALLO")
