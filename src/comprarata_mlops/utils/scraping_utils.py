import random
import time
from datetime import datetime

import requests
from fake_useragent import UserAgent

from .logger import get_logger


class ScrapingUtils:
    """Utilidades para scraping robusto con anti-detección"""

    def __init__(self):
        self.ua = UserAgent()
        self.session = requests.Session()
        self.request_count = 0
        self.start_time = datetime.now()

        # Logger estructurado compartido
        self.logger = get_logger("comprarata.scraping")

        # Headers base realistas para Chile
        self.base_headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "es-CL,es;q=0.8,en;q=0.6",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Cache-Control": "max-age=0",
        }

    def get_headers(self, custom_headers=None):
        """Generar headers realistas con User-Agent rotativo"""
        headers = self.base_headers.copy()
        headers["User-Agent"] = self.ua.random

        if custom_headers:
            headers.update(custom_headers)

        return headers

    def safe_request(self, url, max_retries=3, delay_range=(2, 8), **kwargs):
        """Realizar request con retry logic y anti-detección"""

        for attempt in range(max_retries):
            try:
                # Headers con User-Agent aleatorio
                headers = self.get_headers(kwargs.pop("headers", {}))

                # Delay aleatorio entre requests
                if self.request_count > 0:
                    delay = random.uniform(*delay_range)
                    self.logger.info(
                        f"Esperando {delay:.1f}s antes del request...",
                        extra={
                            "event": "request_delay",
                            "metrics": {"delay_seconds": round(delay, 2)},
                        },
                    )
                    time.sleep(delay)

                self.logger.info(
                    f"Request {self.request_count + 1} a: {url[:50]}...",
                    extra={"event": "request_start", "site": kwargs.get("site", None)},
                )

                # Realizar request
                response = self.session.get(url, headers=headers, timeout=15, **kwargs)

                self.request_count += 1

                # Verificar status code
                if response.status_code == 200:
                    self.logger.info(
                        f"Request exitoso: {len(response.content)} bytes",
                        extra={
                            "event": "request_success",
                            "metrics": {"bytes": len(response.content)},
                        },
                    )
                    return response

                elif response.status_code == 429:
                    # Rate limit - wait longer
                    wait_time = (attempt + 1) * 10
                    self.logger.warning(
                        f"Rate limit detectado. Esperando {wait_time}s...",
                        extra={
                            "event": "rate_limited",
                            "metrics": {"wait_seconds": wait_time},
                        },
                    )
                    time.sleep(wait_time)
                    continue

                elif response.status_code == 403:
                    # 403 Forbidden: reintentar con otra estrategia
                    self.logger.warning(
                        f"403 Forbidden en intento {attempt + 1}",
                        extra={
                            "event": "forbidden",
                            "metrics": {"attempt": attempt + 1},
                        },
                    )
                    if attempt < max_retries - 1:
                        time.sleep(random.uniform(5, 15))
                        continue

                else:
                    self.logger.warning(
                        f"Status {response.status_code} en intento {attempt + 1}",
                        extra={
                            "event": "http_status",
                            "metrics": {
                                "status": response.status_code,
                                "attempt": attempt + 1,
                            },
                        },
                    )
                    if attempt < max_retries - 1:
                        time.sleep(random.uniform(2, 5))
                        continue

                response.raise_for_status()

            except requests.exceptions.Timeout:
                self.logger.warning(
                    f"Timeout en intento {attempt + 1}",
                    extra={"event": "timeout", "metrics": {"attempt": attempt + 1}},
                )
                if attempt < max_retries - 1:
                    time.sleep(random.uniform(3, 8))
                    continue

            except requests.exceptions.ConnectionError:
                self.logger.warning(
                    f"Error de conexión en intento {attempt + 1}",
                    extra={
                        "event": "connection_error",
                        "metrics": {"attempt": attempt + 1},
                    },
                )
                if attempt < max_retries - 1:
                    time.sleep(random.uniform(5, 12))
                    continue

            except Exception as e:
                self.logger.error(
                    f"Error inesperado en intento {attempt + 1}: {e}",
                    extra={
                        "event": "unexpected_error",
                        "metrics": {"attempt": attempt + 1},
                    },
                )
                if attempt < max_retries - 1:
                    time.sleep(random.uniform(3, 8))
                    continue

        self.logger.error(
            f"Falló después de {max_retries} intentos",
            extra={"event": "request_failed"},
        )
        return None

    def get_metrics(self):
        """Obtener métricas de scraping"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        rate = self.request_count / elapsed if elapsed > 0 else 0

        return {
            "total_requests": self.request_count,
            "elapsed_time": elapsed,
            "requests_per_minute": rate * 60,
            "success_rate": 1.0,  # Se podría calcular con requests fallidos
        }

    def reset_session(self):
        """Resetear sesión para cambiar fingerprint"""
        self.session.close()
        self.session = requests.Session()
        self.logger.info("Sesión reiniciada", extra={"event": "session_reset"})

    def adaptive_delay(self, base_delay=3):
        """Delay adaptativo basado en la velocidad de scraping"""
        metrics = self.get_metrics()

        if metrics["requests_per_minute"] > 20:  # Muy rápido
            delay = base_delay * 2
        elif metrics["requests_per_minute"] > 10:  # Moderado
            delay = base_delay * 1.5
        else:  # Lento
            delay = base_delay

        time.sleep(random.uniform(delay * 0.8, delay * 1.2))
