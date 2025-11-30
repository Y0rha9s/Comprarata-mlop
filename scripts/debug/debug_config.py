#!/usr/bin/env python3
"""
Debug de configuración para ver por qué Santa Isabel no se ejecuta
"""

import os
import sys

import yaml

# Agregar path para imports
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))


def debug_config():
    """Debug de configuración"""
    print("DEBUG DE CONFIGURACION")
    print("=" * 30)

    # Cargar configuración
    with open("conf/base/parameters.yml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    scraping_config = config.get("scraping", {})
    enabled_sites = scraping_config.get("enabled_sites", {})

    print(f"Sitios en configuración: {len(enabled_sites)}")

    for site_name, site_config in enabled_sites.items():
        print(f"\nSitio: {site_name}")
        print(f"  Habilitado: {site_config.get('enabled', False)}")
        print(f"  URLs: {site_config.get('urls', [])}")

        if site_config.get("enabled", False):
            urls = site_config.get("urls", [])
            for url in urls:
                print(f"    URL: {url}")

                # Probar categorización
                if "carnes-y-pescados" in url or "Carnes_y_Pescados" in url:
                    category = "Carnes_y_Pescados"
                elif "bebidas" in url or "Bebidas" in url:
                    category = "Bebidas_y_Snacks"
                elif "lacteos" in url or "Lacteos" in url:
                    category = "Lacteos_y_Refrigerados"
                else:
                    category = "General"

                print(f"      Categoría: {category}")


if __name__ == "__main__":
    debug_config()
