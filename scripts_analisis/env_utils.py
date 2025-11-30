import os
from typing import Dict, Optional


def _parse_env_file(path: str) -> Dict[str, str]:
    """Parse a simple .env file without external dependencies."""
    data: Dict[str, str] = {}
    if not os.path.exists(path):
        return data
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip().strip('"').strip("'")
    return data


_ENV_CACHE = None


def _load_env() -> Dict[str, str]:
    global _ENV_CACHE
    if _ENV_CACHE is not None:
        return _ENV_CACHE
    # Try local .env inside repo root (comprarata-mlops)
    repo_root = os.path.dirname(os.path.dirname(__file__))
    env_path = os.path.join(repo_root, ".env")
    _ENV_CACHE = _parse_env_file(env_path)
    return _ENV_CACHE


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    return os.environ.get(key) or _load_env().get(key, default)


def load_db_config(defaults: Optional[Dict[str, str]] = None) -> Dict:
    """Load DB config from environment with sensible defaults."""
    defaults = defaults or {}
    return {
        "host": get_env("DB_HOST", defaults.get("host", "comprarata.cl")),
        "user": get_env("DB_USER", defaults.get("user", "comprar1_admin")),
        "password": get_env(
            "DB_PASSWORD", defaults.get("password", "Tr@vian5824693170")
        ),
        "database": get_env(
            "DB_NAME", defaults.get("database", "comprar1_webscrapping")
        ),
        "charset": "utf8mb4",
        "cursorclass": defaults.get(
            "cursorclass"
        ),  # caller may set pymysql.cursors.DictCursor
    }


def load_ipc_values() -> Dict[str, float]:
    """Return IPC current and previous month from env. Defaults to zeros."""

    def _to_float(val: Optional[str]) -> float:
        try:
            return float(val) if val is not None else 0.0
        except Exception:
            return 0.0

    return {
        "ipc_mes_actual": _to_float(get_env("IPC_MES_ACTUAL", None)),
        "ipc_mes_anterior": _to_float(get_env("IPC_MES_ANTERIOR", None)),
    }
