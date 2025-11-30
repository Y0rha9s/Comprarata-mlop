import yaml


class ConfigManager:
    """Gestor de configuración sin dependencias de Kedro"""

    def __init__(self, config_path="conf/base/parameters.yml"):
        self.config_path = config_path
        self.params = self._load_config()
        self._setup_logging()

    def _load_config(self):
        """Cargar configuración desde YAML"""
        try:
            with open(self.config_path, "r", encoding="utf-8") as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            print(f"Warning: Config file {self.config_path} not found. Using defaults.")
            return self._get_default_config()
        except Exception as e:
            print(f"Error loading config: {e}. Using defaults.")
            return self._get_default_config()

    def _get_default_config(self):
        """Configuración por defecto"""
        return {
            "scraping": {
                "max_pages_per_site": 3,
                "delay_range": {"min": 4, "max": 10},
                "max_retries": 3,
                "timeout": 15,
                "enabled_sites": {"lider": {"name": "Lider", "enabled": True}},
            },
            "data_quality": {
                "min_price": 100,
                "max_price": 100000,
                "min_name_length": 3,
            },
        }

    def _setup_logging(self):
        """Configurar logging compartido con JSON opcional."""
        from .logger import get_logger

        log_config = self.params.get("logging", {})
        level = log_config.get("level", "INFO")
        use_json = log_config.get("json", True)
        get_logger("comprarata", level=level, use_json=use_json)

    def get_enabled_sites(self):
        """Obtener sitios habilitados"""
        sites = self.params.get("scraping", {}).get("enabled_sites", {})
        return {
            name: config
            for name, config in sites.items()
            if config.get("enabled", False)
        }

    def get_scraping_config(self):
        """Obtener configuración de scraping"""
        return self.params.get("scraping", {})

    def validate_product_quality(self, product):
        """Validar calidad de producto"""
        quality_config = self.params.get("data_quality", {})

        price = product.get("precio", 0)
        if price < quality_config.get("min_price", 0):
            return False, "Precio muy bajo"
        if price > quality_config.get("max_price", float("inf")):
            return False, "Precio muy alto"

        name = product.get("nombre", "")
        if len(name) < quality_config.get("min_name_length", 0):
            return False, "Nombre muy corto"

        return True, "OK"
