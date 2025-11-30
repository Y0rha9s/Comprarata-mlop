"""Schemas de datos para la API REST"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class ProductoBase(BaseModel):
    """Schema base de un producto"""

    nombre: str
    marca: Optional[str] = None
    categoria: Optional[str] = None


class ProductoDetalle(ProductoBase):
    """Schema detallado de un producto"""

    id_producto: int
    unidad: Optional[str] = None
    descripcion: Optional[str] = None
    activo: bool = True


class PrecioProducto(BaseModel):
    """Schema de precio de un producto"""

    id_producto: int
    nombre: str
    marca: Optional[str] = None
    precio: float
    precio_por_unidad: Optional[float] = None
    tienda: str
    disponible: bool = True
    fecha_scraping: datetime
    url: Optional[str] = None


class ComparacionPrecios(BaseModel):
    """Schema de comparación de precios"""

    producto: str
    precios: List[PrecioProducto]
    precio_minimo: float
    precio_maximo: float
    tienda_mas_barata: str
    ahorro_potencial: float


class HistorialPrecio(BaseModel):
    """Schema de historial de precios"""

    fecha: datetime
    precio: float
    tienda: str


class MejorSupermercado(BaseModel):
    """Schema de mejor supermercado para lista"""

    tienda: str
    total: float
    productos_disponibles: int
    productos_faltantes: int
    ahorro_vs_mas_caro: float
