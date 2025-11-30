from datetime import datetime

import requests


class ComprarataAPI:
    def __init__(self):
        self.base_url = "https://comprarata.cl/api/endpoints"  # Acceso directo
        # self.base_url = "https://comprarata.cl/api"  # Si .htaccess funciona

    def save_products(self, products_df):
        """Enviar productos scrapeados a la BD remota - NUEVA ESTRUCTURA"""
        products_data = []
        fecha_scraping = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        for _, row in products_df.iterrows():
            # Extraer información del nombre para determinar tipo de empaque
            nombre_completo = str(row.get("nombre", ""))
            nombre_normalizado = self._normalize_product_name(nombre_completo)

            # Determinar si es granel, pack, etc.
            es_granel, es_pack, cantidad_pack, unidad_pack = self._analyze_packaging(
                nombre_completo
            )

            # Extraer medidas y unidades
            medida_individual, unidad_individual = self._extract_individual_measure(
                nombre_completo
            )
            medida_total, unidad_total = self._extract_total_measure(nombre_completo)

            # Calcular precio por unidad
            precio_por_unidad = self._calculate_price_per_unit(
                float(row.get("precio", 0)), medida_individual, unidad_individual
            )

            product = {
                # Campos básicos
                "nombre": nombre_normalizado,  # Nombre normalizado para deduplicación
                "nombre_completo": nombre_completo,  # Nombre completo original
                # Información de empaque
                "tipo_empaque": self._determine_packaging_type(nombre_completo),
                "es_granel": 1 if es_granel else 0,
                "es_pack": 1 if es_pack else 0,
                "cantidad_pack": cantidad_pack,
                "unidad_pack": unidad_pack,
                # Medidas
                "medida_individual": (
                    float(medida_individual) if medida_individual else None
                ),
                "unidad_individual": unidad_individual,
                "medida_total": float(medida_total) if medida_total else None,
                "unidad_total": unidad_total,
                # Precios
                "precio": float(row.get("precio", 0)),
                "precio_original": float(row.get("precio_original", 0)),
                "precio_por_unidad": precio_por_unidad,
                "unidad_venta_granel": unidad_individual if es_granel else None,
                # Información del producto
                "marca": str(row.get("marca", "")),
                "categoria": str(row.get("categoria", "")),
                "supermercado": str(
                    row.get("tienda", "")
                ),  # Cambio: tienda -> supermercado
                "url": str(row.get("url", "")),
                "imagen_url": "",  # Nuevo campo
                # Estado y fechas
                "fecha_scraping": fecha_scraping,
                "disponible": 1 if row.get("disponible", True) else 0,
                "procesado": 0,  # Nuevo campo - por defecto no procesado
                "fecha_procesado": None,  # Nuevo campo
            }
            products_data.append(product)

        try:
            headers = {
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            }
            response = requests.post(
                f"{self.base_url}/productos.php",  # Acceso directo
                json={"productos": products_data},
                headers=headers,
                timeout=30,
            )

            if response.status_code == 200:
                result = response.json()
                insertados = result.get("insertados", 0)
                print(f"{insertados} productos guardados en BD remota")
                return result
            else:
                print(f"Error API: {response.status_code} - {response.text}")
                return None

        except Exception as e:
            print(f"Error conexion API: {e}")
            return None

    def get_stats(self):
        """Obtener estadísticas de la BD"""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            response = requests.get(
                f"{self.base_url}/stats.php", headers=headers, timeout=30
            )
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Error obteniendo stats: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ Error stats: {e}")
            return None

    def test_connection(self):
        """Probar conexión con la API"""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            response = requests.get(
                f"{self.base_url}/stats.php", headers=headers, timeout=30
            )
            if response.status_code == 200:
                print("OK API funcionando correctamente")
                stats = response.json()
                print(
                    f"Productos en BD: {stats.get('stats', {}).get('total_productos', 0)}"
                )
                return True
            else:
                print(f"ERROR: API error: {response.status_code}")
                return False
        except Exception as e:
            print(f"ERROR: No se puede conectar a API: {e}")
            return False

    def _normalize_product_name(self, nombre_completo):
        """Normalizar nombre del producto para deduplicación"""
        import re

        # Convertir a minúsculas
        normalized = nombre_completo.lower()

        # Remover caracteres especiales pero mantener espacios y números
        normalized = re.sub(r"[^\w\s\d]", " ", normalized)

        # Normalizar espacios múltiples
        normalized = re.sub(r"\s+", " ", normalized)

        # Normalizar unidades comunes
        normalized = re.sub(r"\bgramos?\b|\bgrs?\b|\bg\b", "g", normalized)
        normalized = re.sub(r"\bkilos?\b|\bkgs?\b", "kg", normalized)
        normalized = re.sub(r"\blitros?\b|\blt\b", "l", normalized)
        normalized = re.sub(r"\bmililitros?\b", "ml", normalized)
        normalized = re.sub(r"\bunidades?\b|\buds?\b", "u", normalized)

        # Remover números de cantidad para normalizar (ej: "1 kg" -> "kg")
        normalized = re.sub(r"\b\d+(?:\.\d+)?\s*", "", normalized)

        return normalized.strip()

    def _analyze_packaging(self, nombre_completo):
        """Analizar tipo de empaque del producto"""
        import re

        nombre_lower = nombre_completo.lower()

        # Detectar si es granel
        es_granel = any(
            word in nombre_lower for word in ["granel", "a granel", "suelto"]
        )

        # Detectar si es pack
        es_pack = any(
            word in nombre_lower for word in ["pack", "paquete", "x", "unidades"]
        )

        # Extraer cantidad del pack
        cantidad_pack = None
        unidad_pack = None

        if es_pack:
            # Buscar patrones como "6 unidades", "x 4", "pack 3"
            pack_match = re.search(r"(?:pack|paquete|unidades?)\s*(\d+)", nombre_lower)
            if pack_match:
                cantidad_pack = int(pack_match.group(1))
                unidad_pack = "unidades"
            else:
                # Buscar patrones como "x 4", "6x"
                x_match = re.search(r"(\d+)\s*x\s*(\d+)", nombre_lower)
                if x_match:
                    cantidad_pack = int(x_match.group(2))
                    unidad_pack = "unidades"

        return es_granel, es_pack, cantidad_pack, unidad_pack

    def _extract_individual_measure(self, nombre_completo):
        """Extraer medida individual del producto"""
        import re

        nombre_lower = nombre_completo.lower()

        # Buscar patrones de medida individual
        patterns = [
            (r"(\d+(?:\.\d+)?)\s*kg", "kg"),
            (r"(\d+(?:\.\d+)?)\s*g(?:r)?(?:amo)?s?", "g"),
            (r"(\d+(?:\.\d+)?)\s*l(?:itro)?s?", "l"),
            (r"(\d+(?:\.\d+)?)\s*ml", "ml"),
            (r"(\d+)\s*u(?:nidad)?", "unidad"),
        ]

        for pattern, unit in patterns:
            match = re.search(pattern, nombre_lower)
            if match:
                return float(match.group(1)), unit

        return None, None

    def _extract_total_measure(self, nombre_completo):
        """Extraer medida total del producto (para packs)"""
        import re

        nombre_lower = nombre_completo.lower()

        # Para packs, buscar el total
        if "pack" in nombre_lower or "paquete" in nombre_lower:
            # Buscar patrones como "pack 6 x 1kg" -> total = 6kg
            pack_total_match = re.search(
                r"(\d+)\s*x\s*(\d+(?:\.\d+)?)\s*(kg|g|l|ml)", nombre_lower
            )
            if pack_total_match:
                cantidad = int(pack_total_match.group(1))
                medida = float(pack_total_match.group(2))
                unidad = pack_total_match.group(3)
                return cantidad * medida, unidad

        # Si no es pack, usar la medida individual
        return self._extract_individual_measure(nombre_completo)

    def _determine_packaging_type(self, nombre_completo):
        """Determinar tipo de empaque"""
        nombre_lower = nombre_completo.lower()

        if any(word in nombre_lower for word in ["granel", "a granel", "suelto"]):
            return "granel"
        elif any(word in nombre_lower for word in ["pack", "paquete"]):
            return "pack"
        elif any(word in nombre_lower for word in ["envasado", "laminado"]):
            return "envasado"
        else:
            return "individual"

    def _calculate_price_per_unit(self, precio, medida_individual, unidad_individual):
        """Calcular precio por unidad"""
        if not medida_individual or medida_individual <= 0:
            return precio

        if unidad_individual == "g":
            # Convertir gramos a kg para normalizar
            return precio / (medida_individual / 1000)
        elif unidad_individual == "ml":
            # Convertir ml a litros para normalizar
            return precio / (medida_individual / 1000)
        else:
            # kg, l, unidad - usar directamente
            return precio / medida_individual

    def get_products_by_name(self, search_term: str, limit: int = 20) -> list:
        """Buscar productos por nombre"""
        try:
            endpoint = f"{self.base_url}/productos.php"
            params = {"action": "search", "query": search_term, "limit": limit}

            response = requests.get(endpoint, params=params, timeout=30)

            if response.status_code == 200:
                data = response.json()
                return data.get("productos", [])
            else:
                print(f"Error API: {response.status_code}")
                return []

        except Exception as e:
            print(f"Error buscando productos: {e}")
            return []

    def get_product_prices(self, producto_id: int) -> list:
        """Obtener precios de un producto en todas las tiendas"""
        try:
            endpoint = f"{self.base_url}/productos.php"
            params = {"action": "get_prices", "producto_id": producto_id}

            response = requests.get(endpoint, params=params, timeout=30)

            if response.status_code == 200:
                data = response.json()
                return data.get("precios", [])
            else:
                print(f"Error API: {response.status_code}")
                return []

        except Exception as e:
            print(f"Error obteniendo precios: {e}")
            return []

    def get_price_history(self, producto_id: int, days: int = 30) -> list:
        """Obtener historial de precios de un producto"""
        try:
            endpoint = f"{self.base_url}/productos.php"
            params = {"action": "get_history", "producto_id": producto_id, "days": days}

            response = requests.get(endpoint, params=params, timeout=30)

            if response.status_code == 200:
                data = response.json()
                return data.get("historial", [])
            else:
                print(f"Error API: {response.status_code}")
                return []

        except Exception as e:
            print(f"Error obteniendo historial: {e}")
            return []


# Test rápido
if __name__ == "__main__":
    api = ComprarataAPI()
    api.test_connection()
