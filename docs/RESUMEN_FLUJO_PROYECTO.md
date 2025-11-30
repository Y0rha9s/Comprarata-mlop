# Resumen del Flujo del Proyecto (Comprarata MLOps)

Este documento sintetiza el flujo end‑to‑end del proyecto: adquisición de datos (scraping), validación y normalización, ETL a tablas de análisis, EDA y comparativas, modelado y seguimiento (MLOps), orquestación y generación de evidencias para anexos.

## Diagrama de alto nivel

```
[Scrapers] → [JSON + Capturas] → [Validación/Normalización]
           → [ETL → Tablas de análisis] → [EDA/Modelos/Comparativos]
           → [Reportes + Anexos] → [MLOps: MLflow + Monitoreo]
           → [Orquestación: run_all + Scheduler]
```

## Ubicación de componentes y artefactos

- Código y scripts principales: `comprarata-mlops/`
- Scrapers y utilidades de navegación: `comprarata-mlops/scripts/debug/`, `scrapers/`
- Análisis y comparativas: `comprarata-mlops/scripts_analisis/`
- SQL de tablas de análisis: `comprarata-mlops/sql/tablas_analisis.sql`
- Orquestación y tareas: `comprarata-mlops/scripts/run_all.py`, `comprarata-mlops/scripts/setup_scheduler.ps1`
- Configuración y logging: `comprarata-mlops/conf/`, `.env.example`
- Seguimiento de experimentos: `mlflow_tracking/`
- Tests: `comprarata-mlops/tests/`
- Evidencias y salidas: JSON y PNG en la raíz y bajo `comprarata-mlops/` (por ejemplo, `*_products_*.json`, `*_vacuno_*.png`)

## 1) Adquisición de datos (Scraping)

- Objetivo: Obtener productos, precios, tiendas y categorías desde sitios (ej. Unimarc, Tottus, Lider).
- Scripts ejemplo:
  - `comprarata-mlops/scripts/debug/unimarc_extract_vacuno_playwright.py`
  - Capturas y salidas generadas: `unimarc_vacuno_products_playwright.json`, `unimarc_vacuno_playwright.png`
- Utilidades de ubicación/tienda: `scrapers/location_handler.py`
- Buenas prácticas:
  - Ejecutar con límites (`--limit`) para pruebas controladas.
  - Guardar capturas de pantalla en cada etapa de navegación.
  - Registrar logs de selectores y contenedores para trazabilidad.

## 2) Validación y normalización

- Objetivo: Asegurar consistencia de campos y estructura en los JSON obtenidos.
- Scripts de chequeo:
  - `comprarata-mlops/check_productos.py`, `comprarata-mlops/check_tables.py`, `comprarata-mlops/check_tiendas.py`
- Artefactos de calidad:
  - `comprarata-mlops/consistency_report.json`, `comprarata-mlops/coverage.json`
- Resultado: Datos normalizados con campos unificados (`name`, `price`, `store`, `category`, `timestamp`, etc.).

## 3) Persistencia y ETL a tablas de análisis

- Objetivo: Transformar JSON a tablas/marcos listos para análisis.
- Scripts y SQL:
  - `comprarata-mlops/create_analisys_tables.py`
  - `comprarata-mlops/sql/tablas_analisis.sql`
- Resultado: Tablas (locales) que consolidan precios, ofertas y cobertura por tienda/categoría.

## 4) EDA, comparativas y funciones analíticas

- Objetivo: Entender distribuciones, detectar ofertas y comparar con métricas externas.
- Scripts de análisis:
  - `comprarata-mlops/scripts_analisis/analisis_estadisticas.py`
  - `comprarata-mlops/scripts_analisis/deteccion_ofertas.py`
  - `comprarata-mlops/scripts_analisis/comparacion_ipc.py`
- Resultados: Gráficos/tablas con precios por categoría, variaciones temporales, detección de outliers y ofertas.

## 5) Modelado y seguimiento (MLOps)

- Objetivo: Probar modelos (ej. detección de ofertas, forecast de precios) y rastrear experimentos.
- Seguimiento:
  - MLflow local: `mlflow_tracking/` (DB y artefactos)
- Prácticas sugeridas:
  - Definir métricas por experimento (MAE/MAPE para forecasting, precisión/recall para ofertas).
  - Loguear hiperparámetros, métricas y artefactos (gráficas y tablas) en MLflow.

## 6) Orquestación y scheduling

- Objetivo: Ejecutar todo el pipeline en orden y con recurrencia.
- Script de orquestación: `comprarata-mlops/scripts/run_all.py`
- Scheduling en Windows: `comprarata-mlops/scripts/setup_scheduler.ps1`
- Sugerencia de orden:
  1. Scrapers por tienda/categoría.
  2. Validación y normalización.
  3. ETL a tablas de análisis.
  4. EDA y comparativas.
  5. Modelos y logging en MLflow.
  6. Generación de evidencias/anexos.

## 7) Tests y monitoreo

- Objetivo: Asegurar que los cambios no rompan el flujo.
- Ubicación: `comprarata-mlops/tests/` (unit, integration, pipelines)
- Prácticas:
  - Tests de selectores y parsing.
  - Tests de esquema y duplicados.
  - Monitoreo de drift y cobertura de categorías/tiendas.

## 8) Reportes y anexos (evidencias)

- Objetivo: Documentar el flujo con imágenes/JSON para el informe.
- Evidencias sugeridas:
  - Capturas de navegación (inicio, aceptación de cookies, selección de ubicación, grid de productos).
  - Capturas de páginas de detalle (PDP) para validar precios.
  - Gráficas de EDA (distribuciones, correlaciones, variaciones por tienda).
  - Comparativas con IPC u otras fuentes.
- Convenciones de nombre:
  - `tienda_categoria_etapa_timestamp.png` (ej. `unimarc_vacuno_grid_20251102.png`)
  - `tienda_categoria_products_timestamp.json`
  - Guardar metadatos mínimos: `timestamp`, `url`, `store`, `category`, `script`.

## 9) Ejecución punta a punta (comandos clave)

> Asumiendo Windows y entorno local en `c:\Users\fraca\OneDrive\Desktop\comprarata_ml`

- Activar entorno:
  - `.\u200bvenv\u200bScriptsActivate.ps1`
- Instalar dependencias (si fuese necesario):
  - `pip install -r comprarata-mlops\requirements.txt`
- Scraping puntual (ejemplo Unimarc Playwright):
  - `python comprarata-mlops\scripts\debug\unimarc_extract_vacuno_playwright.py --limit 100`
- Validaciones:
  - `python comprarata-mlops\scripts\run_tests.py`
- ETL a tablas:
  - `python comprarata-mlops\create_analisys_tables.py`
- Análisis y comparativas:
  - `python comprarata-mlops\scripts_analisis\analisis_estadisticas.py`
  - `python comprarata-mlops\scripts_analisis\comparacion_ipc.py`
- Orquestación completa:
  - `python comprarata-mlops\scripts\run_all.py`

## 10) Métricas y KPIs recomendados por etapa

- Adquisición: `#productos extraídos`, `%con precio`, `tiempo por tienda`, `errores`.
- Validación: `%duplicados`, `%faltantes`, `consistencia de esquema`.
- ETL: `latencia`, `filas por categoría/tienda`, `tasa de normalización`.
- EDA: `variación de precios`, `ofertas detectadas`, `outliers`.
- Modelado: `métricas (MAE/MAPE/Precision/Recall)`, `estabilidad temporal`.
- Operación: `éxito de jobs`, `drift`, `cobertura de tiendas/categorías`.

## 11) Mejoras propuestas (roadmap)

- Unificar configuración con `.env` y `conf/` para tiendas/ubicaciones.
- Robustecer extracción de precios (fallback PDP y correlación por posiciones).
- Añadir reportes automáticos (HTML/PDF) con tablas y gráficas.
- Contenerización con `Dockerfile`/`docker-compose.yml` para ejecución reproducible.
- Agregar dashboards simples (ej. Streamlit) para visualizar métricas.

---

Este resumen complementa `RESUMEN_SCRAPING.md` y sirve como guía operativa y de documentación para el informe final del proyecto.
