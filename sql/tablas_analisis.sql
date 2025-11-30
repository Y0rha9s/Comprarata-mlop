-- ============================================
-- TABLAS PARA ANÁLISIS Y ML
-- CompraRata - Noviembre 2025
-- ============================================

-- Tabla 1: Análisis estadísticos por categoría
CREATE TABLE IF NOT EXISTS analisis_estadisticas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    categoria VARCHAR(100) NOT NULL,
    promedio_precio DECIMAL(10,2),
    precio_min DECIMAL(10,2),
    precio_max DECIMAL(10,2),
    total_productos INT DEFAULT 0,
    variacion_mensual DECIMAL(5,2) COMMENT 'Porcentaje variación último mes',
    desviacion_estandar DECIMAL(10,2),
    fecha_analisis DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_categoria (categoria),
    INDEX idx_fecha (fecha_analisis)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Estadísticas agregadas por categoría de productos';

-- Tabla 2: Predicciones de precios con ML
CREATE TABLE IF NOT EXISTS predicciones_precios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    producto_id VARCHAR(36) NOT NULL COMMENT 'UUID del producto',
    nombre_producto VARCHAR(255),
    tienda VARCHAR(50),
    precio_actual DECIMAL(10,2),
    precio_predicho DECIMAL(10,2),
    confianza DECIMAL(5,2) COMMENT 'Porcentaje 0-100',
    diferencia DECIMAL(10,2) COMMENT 'precio_actual - precio_predicho',
    modelo_usado VARCHAR(50) DEFAULT 'RandomForest',
    fecha_prediccion DATETIME DEFAULT CURRENT_TIMESTAMP,
    valido_hasta DATE COMMENT 'Fecha hasta cuando es válida la predicción',
    INDEX idx_producto (producto_id),
    INDEX idx_tienda (tienda),
    INDEX idx_fecha (fecha_prediccion)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Predicciones de precios generadas por modelos ML';

-- Tabla 3: Comparación con IPC Chile
CREATE TABLE IF NOT EXISTS comparacion_ipc (
    id INT AUTO_INCREMENT PRIMARY KEY,
    producto_id VARCHAR(36) NOT NULL,
    nombre_producto VARCHAR(255),
    categoria VARCHAR(100),
    precio_actual DECIMAL(10,2),
    precio_mes_anterior DECIMAL(10,2),
    variacion_producto DECIMAL(5,2) COMMENT 'Porcentaje variación del producto',
    ipc_mes_actual DECIMAL(10,2) COMMENT 'Índice IPC del mes',
    ipc_mes_anterior DECIMAL(10,2),
    variacion_ipc DECIMAL(5,2) COMMENT 'Porcentaje variación IPC',
    diferencia DECIMAL(5,2) COMMENT 'variacion_producto - variacion_ipc',
    sobre_ipc BOOLEAN COMMENT 'TRUE si producto subió más que IPC',
    fecha_analisis DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_producto (producto_id),
    INDEX idx_categoria (categoria),
    INDEX idx_sobre_ipc (sobre_ipc),
    INDEX idx_fecha (fecha_analisis)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Comparación de variación de precios vs inflación oficial (IPC)';

-- Tabla 4: Detección automática de ofertas
CREATE TABLE IF NOT EXISTS ofertas_detectadas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    producto_id VARCHAR(36) NOT NULL,
    nombre_producto VARCHAR(255),
    marca VARCHAR(100),
    tienda VARCHAR(50) NOT NULL,
    categoria VARCHAR(100),
    precio_actual DECIMAL(10,2) NOT NULL,
    precio_promedio_historico DECIMAL(10,2) COMMENT 'Promedio últimos 30 días',
    precio_minimo_historico DECIMAL(10,2) COMMENT 'Precio más bajo registrado',
    descuento_porcentaje DECIMAL(5,2) COMMENT 'Porcentaje descuento vs promedio',
    ahorro_pesos DECIMAL(10,2) COMMENT 'Ahorro en pesos vs promedio',
    es_oferta BOOLEAN DEFAULT FALSE COMMENT 'TRUE si descuento >= 15%',
    nivel_oferta VARCHAR(20) COMMENT 'EXCELENTE, BUENA, MODERADA',
    fecha_deteccion DATETIME DEFAULT CURRENT_TIMESTAMP,
    fecha_expiracion DATE COMMENT 'Estimado hasta cuando dura',
    activa BOOLEAN DEFAULT TRUE,
    INDEX idx_producto (producto_id),
    INDEX idx_tienda (tienda),
    INDEX idx_categoria (categoria),
    INDEX idx_es_oferta (es_oferta),
    INDEX idx_activa (activa),
    INDEX idx_fecha (fecha_deteccion)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Ofertas detectadas automáticamente por análisis de precios históricos';

-- Tabla 5: Log de ejecuciones de análisis
CREATE TABLE IF NOT EXISTS log_analisis (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tipo_analisis VARCHAR(50) NOT NULL COMMENT 'estadisticas, predicciones, ipc, ofertas',
    registros_procesados INT DEFAULT 0,
    registros_insertados INT DEFAULT 0,
    registros_actualizados INT DEFAULT 0,
    errores INT DEFAULT 0,
    tiempo_ejecucion INT COMMENT 'Segundos',
    estado VARCHAR(20) DEFAULT 'exitoso' COMMENT 'exitoso, fallido, parcial',
    mensaje TEXT COMMENT 'Detalles adicionales',
    fecha_ejecucion DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_tipo (tipo_analisis),
    INDEX idx_fecha (fecha_ejecucion),
    INDEX idx_estado (estado)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Log de ejecuciones de scripts de análisis';
