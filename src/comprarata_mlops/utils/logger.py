import json
import logging
import sys


class JsonFormatter(logging.Formatter):
    """Formato JSON minimalista para logs estructurados."""

    def format(self, record: logging.LogRecord) -> str:
        log = {
            "timestamp": self.formatTime(record, datefmt="%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Contexto adicional si existe
        if hasattr(record, "site"):
            log["site"] = getattr(record, "site")
        if hasattr(record, "event"):
            log["event"] = getattr(record, "event")
        if hasattr(record, "metrics"):
            log["metrics"] = getattr(record, "metrics")

        return json.dumps(log, ensure_ascii=False)


def get_logger(
    name: str = "comprarata", level: str = "INFO", use_json: bool = True
) -> logging.Logger:
    """Crear/obtener logger compartido con formato JSON por defecto."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    handler = logging.StreamHandler(sys.stdout)
    if use_json:
        formatter: logging.Formatter = JsonFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False
    return logger
