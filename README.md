# 🛒 CompraRata MLOps

Sistema de web scraping y machine learning para análisis de precios de supermercados chilenos.

[![Tests](https://img.shields.io/badge/tests-5%2F5%20passing-success)](tests/)
[![Coverage](https://img.shields.io/badge/coverage-31%25-yellow)](htmlcov/)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

---

## 📋 Descripción

CompraRata MLOps es un pipeline automatizado que:

- 🕷️ **Scraping** de precios de múltiples supermercados (Lider, Santa Isabel, Jumbo, Tottus, Unimarc)
- 🔄 **ETL** con Kedro para procesamiento de datos
- 🤖 **Machine Learning** para predicción de precios
- 📊 **Dashboard** interactivo con Streamlit
- 📈 **MLflow** para tracking de experimentos
- 🗄️ **Base de datos** MySQL para almacenamiento

---

## 🚀 Inicio Rápido

### Prerrequisitos

- Python 3.9+
- MySQL/MariaDB
- Git

### Instalación

```bash
# Clonar repositorio
git clone https://github.com/tu-usuario/comprarata-mlops.git
cd comprarata-mlops

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales
```

### Ejecución

```bash
# Ejecutar pipeline completo
kedro run

# Ejecutar pipeline específico
kedro run --pipeline=scraping
kedro run --pipeline=machine_learning

# Iniciar dashboard
streamlit run src/comprarata_mlops/dashboard/main.py

# Ver experimentos MLflow
mlflow ui
# Abrir: http://localhost:5000
```

---

## 📊 Arquitectura

```
┌─────────────┐
│  Scraping   │ → Web scraping de supermercados
└──────┬──────┘
       ↓
┌──────────────────┐
│ Feature Engineer │ → 29 características extraídas
└──────┬───────────┘
       ↓
┌─────────────────┐
│ Machine Learning│ → RandomForest para predicción
└──────┬──────────┘
       ↓
┌──────────────┐
│  MLflow      │ → Tracking de experimentos
└──────────────┘
```

---

## 📁 Estructura del Proyecto

```
comprarata-mlops/
├── src/comprarata_mlops/       # Código fuente
│   ├── pipelines/              # Pipelines Kedro
│   │   ├── scraping/           # Web scraping
│   │   ├── feature_engineering/# Feature engineering
│   │   └── machine_learning/   # ML models
│   ├── utils/                  # Utilidades
│   └── dashboard/              # Streamlit dashboard
├── tests/                      # Tests
│   ├── unit/                   # Tests unitarios
│   └── integration/            # Tests de integración
├── conf/                       # Configuración Kedro
├── data/                       # Datos (gitignored)
├── mlflow_tracking/            # Experimentos MLflow
├── scripts/                    # Scripts utilitarios
│   ├── debug/                  # Scripts de debug
│   └── validation/             # Scripts de validación
└── sql/                        # Esquemas de BD
```

---

## 🛠️ Desarrollo

### Configurar pre-commit

```bash
# Instalar hooks
pre-commit install

# Ejecutar manualmente
pre-commit run --all-files
```

### Ejecutar tests

```bash
# Todos los tests
pytest tests/ -v

# Con cobertura
pytest tests/ --cov=src/comprarata_mlops --cov-report=html

# Tests específicos
pytest tests/unit/ -v
pytest tests/integration/ -v
```

### Formateo de código

```bash
# Black (formateo)
black src/ tests/

# Ruff (linting)
ruff check src/ tests/ --fix
```

---

## 📊 Pipelines

### 1. Scraping Pipeline

Extrae productos de supermercados chilenos.

**Sitios soportados:**
- ✅ Lider (181 productos)
- ✅ Santa Isabel (61 productos)
- 🔄 Jumbo (en desarrollo)
- 🔄 Tottus (en desarrollo)
- 🔄 Unimarc (en desarrollo)

**Ejecución:**
```bash
kedro run --pipeline=scraping
```

### 2. Feature Engineering Pipeline

Extrae 29 características de los productos:
- Precio por unidad
- Marca
- Categoría
- Features de texto
- Y más...

**Ejecución:**
```bash
kedro run --pipeline=feature_engineering
```

### 3. Machine Learning Pipeline

Entrena modelo RandomForest para predicción de precios.

**Métricas actuales:**
- Test R²: 0.65-0.75
- Test MAE: $4,000-$6,000
- Test RMSE: $6,000-$10,000

**Ejecución:**
```bash
kedro run --pipeline=machine_learning
```

---

## 🗄️ Base de Datos

### Tablas Principales

- `productos` - Catálogo de productos
- `analisis_estadisticas` - Estadísticas por categoría
- `predicciones_precios` - Predicciones ML
- `comparacion_ipc` - Comparación con IPC Chile
- `ofertas_detectadas` - Ofertas automáticas
- `log_analisis` - Log de ejecuciones

### Crear tablas

```bash
python create_analisys_tables.py
```

---

## 📈 MLflow

### Ver experimentos

```bash
# Iniciar UI
mlflow ui

# Abrir navegador
http://localhost:5000
```

### Experimentos disponibles

- `comprarata_ml` - Experimentos de ML
- `comprarata_scraping` - Métricas de scraping

---

## 🧪 Testing

### Cobertura actual

- **31%** de cobertura total
- **5/5 tests** pasando
- **0 errores críticos**

### Ejecutar validaciones

```bash
# Validar tablas de BD
python scripts/validation/validate_database_tables.py

# Validar consistencia de datos
python scripts/validation/check_data_consistency.py

# Analizar logs
python scripts/validation/analyze_logs.py
```

---

## 📦 Despliegue

### Docker (Futuro)

```bash
# Build
docker-compose build

# Run
docker-compose up
```

### Variables de Entorno

Configurar en `.env`:

```env
DB_HOST=tu-servidor.com
DB_USER=usuario
DB_PASSWORD=password
MLFLOW_TRACKING_URI=file:./mlflow_tracking
```

---

## 📝 Configuración

### Parámetros principales

Editar `conf/base/parameters.yml`:

```yaml
scraping:
  max_pages_per_site: 4
  delay_range:
    min: 4
    max: 10
  enabled_sites:
    lider:
      enabled: true
    santa_isabel:
      enabled: true
```

---

## 🤝 Contribuir

1. Fork el proyecto
2. Crear branch (`git checkout -b feature/nueva-funcionalidad`)
3. Commit cambios (`git commit -m 'Agregar nueva funcionalidad'`)
4. Push a branch (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request

### Guidelines

- Seguir estilo Black
- Agregar tests para nuevo código
- Actualizar documentación
- Pasar pre-commit hooks

---

## 📄 Licencia

Este proyecto es privado y de uso interno.

---

## 👥 Autores

- **Uni** - Desarrollo principal

---

## 🙏 Agradecimientos

- Kedro por el framework de pipelines
- MLflow por tracking de experimentos
- Streamlit por el dashboard

---

## 📞 Soporte

Para preguntas o issues, contactar al equipo de desarrollo.

---

**Versión:** 1.0.0
**Última actualización:** Noviembre 2025

---

## 🚀 Guía de Ejecución (CLI)

Prerequisitos:
- Python 3.10+ y `venv` activado: `venv\Scripts\activate`
- Dependencias: `pip install -r requirements.txt`

Comandos útiles:
- Ejecutar tests: `python -m pytest -q`
- Validación de consistencia: `python scripts\validation\check_data_consistency.py`
- Crear tablas de análisis: `python create_analisys_tables.py`
- Scripts de análisis: `python scripts_analisis\analisis_estadisticas.py`
- Checks rápidos:
  - `python check_tables.py`
  - `python check_productos.py`
  - `python check_tiendas.py`

### Ejecución en orden (Run-All)

Para ejecutar todo en orden y revisar rápidamente el estado del proyecto, usa el orquestador:

- `python scripts/run_all.py` ejecuta tests y validación de consistencia.
- Opcionalmente:
  - `python scripts/run_all.py --scraping-sample` corre un muestreo rápido de scraping (1 página por sitio).
  - `python scripts/run_all.py --ml-training` ejecuta el script de prueba de entrenamiento ML.

El script muestra un resumen final con el estado de cada paso y consejos para lanzar MLflow UI, Dashboard y API ML.

---

## 🐳 Ejecución con Docker

Requisitos:
- Docker y Docker Compose instalados.
- Archivo `.env` con variables necesarias (ver `.env.example`).

Comandos:
- Levantar servicios: `docker-compose up -d`
- Ver logs: `docker-compose logs -f`
- Apagar: `docker-compose down`

Notas:
- Asegúrate de mapear volúmenes para persistir datos (MLflow, artefactos, bases de datos).
- Para entornos productivos, define recursos y políticas de restart en `docker-compose.yml`.

---

## 📈 Instrucciones MLflow

Estructura local disponible:
- `mlflow_tracking/mlflow.db` (SQLite backend)
- `mlflow_tracking/artifacts/` (artefactos)

Servidor local (PowerShell):
- `venv\Scripts\mlflow.exe server --backend-store-uri sqlite:///mlflow_tracking/mlflow.db --default-artifact-root mlflow_tracking/artifacts --host 0.0.0.0 --port 5000`

Configurar tracking URI en la sesión:
- PowerShell: `$env:MLFLOW_TRACKING_URI = "http://localhost:5000"`
- Verifica en código que las llamadas a MLflow respeten `MLFLOW_TRACKING_URI`.

Migración desde `mlflow_tracking_old`:
- Preferir `mlflow_tracking/` para nuevas ejecuciones.
- Respaldar `mlflow_tracking_old/models` si se requieren artefactos históricos.

---

## ✅ Checklist de Despliegue

Configuración y secretos:
- `.env` completo (DB, credenciales, endpoints, claves externas).
- `conf/logging.yml` revisado para nivel y destinos de log.

Base de datos:
- Acceso validado y usuario con permisos mínimos necesarios.
- Tablas de análisis creadas: `python create_analisys_tables.py`.

Pipelines y validaciones:
- Tests pasan: `python -m pytest -q`.
- Validación de consistencia ejecutada: `python scripts\validation\check_data_consistency.py` y revisar `consistency_report.json`.

MLflow:
- Servidor corriendo y accesible.
- `MLFLOW_TRACKING_URI` configurado en entorno.

Contenedores:
- `docker-compose up -d` sin errores.
- Volúmenes definidos para persistencia.

Operación:
- Scheduler configurado (Windows): `scripts\setup_scheduler.ps1`.
- Monitoreo básico de logs y métricas.
- Backups programados para BD y MLflow.

---
