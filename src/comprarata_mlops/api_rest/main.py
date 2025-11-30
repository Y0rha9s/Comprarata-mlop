"""API REST principal para ComparaRata"""

import os
import sys
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))

from src.comprarata_mlops.api_rest.schemas import (
    ComparacionPrecios,
    HistorialPrecio,
    MejorSupermercado,
    ProductoDetalle,
)
from src.comprarata_mlops.utils.api_client import ComprarataAPI

# Inicializar FastAPI
app = FastAPI(
    title="ComparaRata API",
    description="API REST para comparación de precios de supermercados",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS para permitir acceso desde PHP
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cliente de BD
api_client = ComprarataAPI()


@app.get("/")
async def root():
    """Health check de la API"""
    return {
        "status": "online",
        "version": "1.0.0",
        "endpoints": {
            "buscar": "/api/productos/buscar",
            "comparar": "/api/productos/comparar",
            "historial": "/api/productos/historial",
            "mejor_supermercado": "/api/lista/mejor-supermercado",
        },
    }


@app.get("/api/productos/buscar", response_model=List[ProductoDetalle])
async def buscar_productos(
    query: str = Query(..., description="Término de búsqueda"),
    categoria: Optional[str] = Query(None, description="Filtrar por categoría"),
    limit: int = Query(20, ge=1, le=100, description="Límite de resultados"),
):
    """
    Buscar productos por nombre o categoría

    **Ejemplo:** `/api/productos/buscar?query=pollo&limit=10`
    """
    try:
        # Obtener productos de la BD
        productos = api_client.get_products_by_name(query, limit=limit)

        if not productos:
            return []

        # Filtrar por categoría si se especifica
        if categoria:
            productos = [p for p in productos if p.get("categoria") == categoria]

        return productos

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error buscando productos: {str(e)}"
        )


@app.get("/api/productos/comparar", response_model=ComparacionPrecios)
async def comparar_precios(
    producto_id: int = Query(..., description="ID del producto a comparar")
):
    """
    Comparar precios de un producto entre todos los supermercados

    **Ejemplo:** `/api/productos/comparar?producto_id=123`
    """
    try:
        # Obtener precios del producto en todas las tiendas
        precios = api_client.get_product_prices(producto_id)

        if not precios:
            raise HTTPException(status_code=404, detail="Producto no encontrado")

        # Calcular estadísticas
        precios_valores = [p["precio"] for p in precios]
        precio_min = min(precios_valores)
        precio_max = max(precios_valores)

        tienda_mas_barata = next(
            p["tienda"] for p in precios if p["precio"] == precio_min
        )
        ahorro = precio_max - precio_min

        return {
            "producto": precios[0]["nombre"],
            "precios": precios,
            "precio_minimo": precio_min,
            "precio_maximo": precio_max,
            "tienda_mas_barata": tienda_mas_barata,
            "ahorro_potencial": ahorro,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error comparando precios: {str(e)}"
        )


@app.get("/api/productos/historial", response_model=List[HistorialPrecio])
async def obtener_historial(
    producto_id: int = Query(..., description="ID del producto"),
    dias: int = Query(30, ge=1, le=365, description="Días de historial"),
):
    """
    Obtener historial de precios de un producto

    **Ejemplo:** `/api/productos/historial?producto_id=123&dias=90`
    """
    try:
        historial = api_client.get_price_history(producto_id, days=dias)

        if not historial:
            raise HTTPException(
                status_code=404, detail="No hay historial para este producto"
            )

        return historial

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error obteniendo historial: {str(e)}"
        )


@app.post("/api/lista/mejor-supermercado", response_model=List[MejorSupermercado])
async def mejor_supermercado_para_lista(productos_ids: List[int]):
    """
        Determinar qué supermercado es mejor para una lista de compras

        **Body JSON:**
    ```json
        [123, 456, 789]
    ```
    """
    try:
        if not productos_ids:
            raise HTTPException(status_code=400, detail="Lista de productos vacía")

        # Obtener precios de todos los productos en todas las tiendas
        comparacion = {}

        for producto_id in productos_ids:
            precios = api_client.get_product_prices(producto_id)

            for precio in precios:
                tienda = precio["tienda"]
                if tienda not in comparacion:
                    comparacion[tienda] = {
                        "total": 0,
                        "productos_disponibles": 0,
                        "productos_faltantes": 0,
                    }

                comparacion[tienda]["total"] += precio["precio"]
                comparacion[tienda]["productos_disponibles"] += 1

        # Calcular productos faltantes
        for tienda in comparacion:
            comparacion[tienda]["productos_faltantes"] = (
                len(productos_ids) - comparacion[tienda]["productos_disponibles"]
            )

        # Ordenar por total
        resultado = []
        totales = [v["total"] for v in comparacion.values()]
        total_maximo = max(totales) if totales else 0

        for tienda, datos in sorted(comparacion.items(), key=lambda x: x[1]["total"]):
            resultado.append(
                {
                    "tienda": tienda,
                    "total": datos["total"],
                    "productos_disponibles": datos["productos_disponibles"],
                    "productos_faltantes": datos["productos_faltantes"],
                    "ahorro_vs_mas_caro": total_maximo - datos["total"],
                }
            )

        return resultado

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error calculando mejor supermercado: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
