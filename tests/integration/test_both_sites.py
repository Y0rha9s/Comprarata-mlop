#!/usr/bin/env python3
"""
Script de prueba para verificar que Lider y Santa Isabel funcionen simultáneamente
"""

import os
import sys

# Agregar path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))


def test_both_sites():
    """Prueba que ambos sitios funcionen simultáneamente"""
    print("Probando Lider y Santa Isabel simultaneamente...")

    try:
        # Importar la función principal de scraping
        from comprarata_mlops.pipelines.scraping.nodes import (
            scrape_chilean_supermarkets,
        )

        print("Iniciando scraping de ambos sitios...")
        df = scrape_chilean_supermarkets(
            max_pages=5
        )  # Procesar más páginas para incluir Santa Isabel

        if not df.empty:
            print(f"\nRESUMEN FINAL: {len(df)} productos extraidos")
            print("\nPor supermercado:")
            print(df.groupby("tienda").size())

            print("\nMuestra de productos por sitio:")
            for tienda in df["tienda"].unique():
                productos_tienda = df[df["tienda"] == tienda]
                print(f"\n{tienda}:")
                for i, (_, producto) in enumerate(productos_tienda.head(3).iterrows()):
                    print(
                        f"  {i+1}. {producto['nombre'][:50]}... - ${producto['precio']}"
                    )
        else:
            print("\nNo se obtuvieron productos en esta ejecucion")

    except Exception as e:
        print(f"Error en la prueba: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    test_both_sites()
