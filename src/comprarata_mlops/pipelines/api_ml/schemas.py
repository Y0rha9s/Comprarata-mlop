"""Schemas de Pydantic para la API ML"""

from typing import List, Optional

from pydantic import BaseModel, Field


class ProductFeatures(BaseModel):
    """Features de un producto para predicción"""

    nombre: str = Field(..., description="Nombre del producto")
    tienda: str = Field(..., description="Tienda donde se encuentra")
    categoria: Optional[str] = Field(None, description="Categoría del producto")

    class Config:
        json_schema_extra = {
            "example": {
                "nombre": "Pollo Pechuga Deshuesada 1 kg",
                "tienda": "Lider",
                "categoria": "Carnes_y_Pescados",
            }
        }


class PricePrediction(BaseModel):
    """Respuesta de predicción de precio"""

    producto: str
    precio_predicho: float
    confianza: float
    features_usadas: List[str]


class HealthCheck(BaseModel):
    """Health check de la API"""

    status: str
    model_loaded: bool
    model_version: Optional[str] = None
