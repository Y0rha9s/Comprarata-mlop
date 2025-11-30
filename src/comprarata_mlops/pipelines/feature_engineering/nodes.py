import re
from typing import Dict

import pandas as pd


def extract_advanced_features(df: pd.DataFrame) -> pd.DataFrame:
    """Extraer características avanzadas de productos scraped"""

    df_features = df.copy()

    # 1. Price per unit normalizado
    df_features["price_per_unit"] = calculate_price_per_unit(df_features)

    # 2. Extracción de marca mejorada
    df_features["marca_mejorada"] = df_features["nombre"].apply(extract_brand_advanced)

    # 3. Clasificación automática de categoría
    df_features["categoria_automatica"] = df_features["nombre"].apply(
        classify_category_auto
    )

    # 4. Limpieza y normalización de nombres
    df_features["nombre_normalizado"] = df_features["nombre"].apply(
        normalize_product_name
    )

    # 5. Features de texto
    df_features["nombre_length"] = df_features["nombre"].str.len()
    df_features["word_count"] = df_features["nombre"].str.split().str.len()

    # 6. Features temporales
    df_features["extraction_hour"] = pd.Timestamp.now().hour
    df_features["extraction_day_of_week"] = pd.Timestamp.now().dayofweek
    df_features["is_weekend"] = df_features["extraction_day_of_week"].isin([5, 6])

    return df_features


def calculate_price_per_unit(df: pd.DataFrame) -> pd.Series:
    """Calcular precio por unidad normalizada"""

    def extract_price_per_unit(row):
        nombre = str(row["nombre"]).lower()
        precio = row["precio"]

        # Buscar cantidad y unidad
        # Patrones para kg
        kg_match = re.search(r"(\d+(?:\.\d+)?)\s*kg", nombre)
        if kg_match:
            cantidad = float(kg_match.group(1))
            return precio / cantidad  # precio por kg

        # Patrones para gramos
        gr_match = re.search(r"(\d+(?:\.\d+)?)\s*g(?:r)?(?:amo)?s?", nombre)
        if gr_match:
            cantidad = float(gr_match.group(1))
            return precio / (cantidad / 1000)  # convertir a kg

        # Patrones para litros
        l_match = re.search(r"(\d+(?:\.\d+)?)\s*l(?:itro)?s?", nombre)
        if l_match:
            cantidad = float(l_match.group(1))
            return precio / cantidad  # precio por litro

        # Patrones para ml
        ml_match = re.search(r"(\d+(?:\.\d+)?)\s*ml", nombre)
        if ml_match:
            cantidad = float(ml_match.group(1))
            return precio / (cantidad / 1000)  # convertir a litros

        # Patrones para unidades
        unit_match = re.search(r"(\d+)\s*u(?:nidad)?", nombre)
        if unit_match:
            cantidad = float(unit_match.group(1))
            return precio / cantidad

        # Si no encuentra unidad, retornar precio original
        return precio

    return df.apply(extract_price_per_unit, axis=1)


def extract_brand_advanced(nombre: str) -> str:
    """Extracción mejorada de marca con diccionario chileno"""

    # Diccionario de marcas chilenas conocidas
    marcas_chilenas = {
        "ariztia",
        "superpollo",
        "carozzi",
        "soprole",
        "colun",
        "surlat",
        "lider",
        "jumbo",
        "santa rosa",
        "calipso",
        "chef",
        "ideal",
        "tucapel",
        "gourmet",
        "selecta",
        "maravilla",
        "cuisine & co",
        "bells",
        "cecinas san jorge",
        "otto kunz",
        "copagro",
        "sadia",
        "costa",
        "llanquihue",
        "manjar",
        "nutrabien",
        "milo",
        "nescafe",
    }

    nombre_lower = nombre.lower()
    words = nombre_lower.split()

    # Buscar marca conocida en las primeras 3 palabras
    for word in words[:3]:
        word_clean = re.sub(r"[^\w]", "", word)
        if word_clean in marcas_chilenas:
            return word_clean.title()

    # Si no encuentra marca conocida, usar primera palabra
    return words[0].title() if words else "Sin marca"


def classify_category_auto(nombre: str) -> str:
    """Clasificación automática de categoría basada en palabras clave"""

    categorias = {
        "Carnes_y_Pescados": [
            "pollo",
            "carne",
            "vacuno",
            "cerdo",
            "pescado",
            "salmon",
            "merluza",
            "pechuga",
            "muslo",
            "filete",
            "chuleta",
            "lomo",
            "asado",
            "salchicha",
            "chorizo",
            "cecina",
            "jamon",
            "atun",
            "sardina",
        ],
        "Lacteos": [
            "leche",
            "yogurt",
            "queso",
            "mantequilla",
            "crema",
            "quesillo",
            "ricotta",
            "mozzarella",
            "parmesano",
            "manjar",
        ],
        "Bebidas": [
            "bebida",
            "jugo",
            "agua",
            "gaseosa",
            "coca",
            "sprite",
            "fanta",
            "te",
            "cafe",
            "cerveza",
            "vino",
            "pisco",
            "energetica",
        ],
        "Despensa": [
            "arroz",
            "fideos",
            "pasta",
            "aceite",
            "azucar",
            "sal",
            "harina",
            "lentejas",
            "porotos",
            "quinoa",
            "avena",
            "cereal",
            "galletas",
            "conserva",
            "salsa",
            "condimento",
        ],
        "Verduras_y_Frutas": [
            "tomate",
            "lechuga",
            "cebolla",
            "zanahoria",
            "papa",
            "manzana",
            "platano",
            "naranja",
            "limon",
            "palta",
            "apio",
            "pimiento",
        ],
    }

    nombre_lower = nombre.lower()

    for categoria, keywords in categorias.items():
        if any(keyword in nombre_lower for keyword in keywords):
            return categoria

    return "General"


def normalize_product_name(nombre: str) -> str:
    """Normalizar nombres de productos para mejor matching"""

    # Convertir a minúsculas
    normalized = nombre.lower()

    # Remover caracteres especiales pero mantener espacios y números
    normalized = re.sub(r"[^\w\s\d]", " ", normalized)

    # Normalizar espacios múltiples
    normalized = re.sub(r"\s+", " ", normalized)

    # Normalizar unidades comunes
    normalized = re.sub(r"\bgramos?\b|\bgrs?\b|\bg\b", "g", normalized)
    normalized = re.sub(r"\bkilos?\b|\bkgs?\b", "kg", normalized)
    normalized = re.sub(r"\blitros?\b|\blt\b", "l", normalized)
    normalized = re.sub(r"\bmililitros?\b", "ml", normalized)
    normalized = re.sub(r"\bunidades?\b|\buds?\b", "u", normalized)

    return normalized.strip()


def create_product_features_summary(df: pd.DataFrame) -> Dict:
    """Crear resumen de features extraídas"""

    summary = {
        "total_products": len(df),
        "unique_brands": df["marca_mejorada"].nunique(),
        "categories_found": df["categoria_automatica"].value_counts().to_dict(),
        "price_stats": {
            "mean": df["precio"].mean(),
            "median": df["precio"].median(),
            "min": df["precio"].min(),
            "max": df["precio"].max(),
        },
        "price_per_unit_stats": {
            "mean": df["price_per_unit"].mean(),
            "median": df["price_per_unit"].median(),
            "min": df["price_per_unit"].min(),
            "max": df["price_per_unit"].max(),
        },
    }

    return summary


def extract_seasonal_features(df: pd.DataFrame) -> pd.DataFrame:
    """Extraer features temporales y estacionales"""

    df_seasonal = df.copy()
    current_date = pd.Timestamp.now()

    # Features temporales específicas
    df_seasonal["month"] = current_date.month
    df_seasonal["quarter"] = current_date.quarter
    df_seasonal["is_holiday_season"] = current_date.month in [11, 12, 1]  # Nov-Ene
    df_seasonal["is_summer"] = current_date.month in [12, 1, 2, 3]  # Verano chileno
    df_seasonal["is_winter"] = current_date.month in [6, 7, 8]  # Invierno chileno

    return df_seasonal


def analyze_competitor_products(df: pd.DataFrame) -> pd.DataFrame:
    """Analizar productos entre competidores"""

    df_competitor = df.copy()

    # Contar productos por tienda
    store_counts = df.groupby("tienda").size()
    df_competitor["products_in_store"] = df_competitor["tienda"].map(store_counts)

    # Identificar productos que aparecen en múltiples tiendas
    product_counts = df.groupby("nombre_normalizado")["tienda"].nunique()
    df_competitor["available_in_stores"] = df_competitor["nombre_normalizado"].map(
        product_counts
    )
    df_competitor["is_multi_store"] = df_competitor["available_in_stores"] > 1

    # Ranking de precio por producto similar
    df_competitor["price_rank"] = df.groupby("nombre_normalizado")["precio"].rank(
        method="min"
    )

    return df_competitor


def deduplicate_similar_products(
    df: pd.DataFrame, similarity_threshold: float = 0.8
) -> pd.DataFrame:
    """Identificar productos similares entre tiendas"""

    from difflib import SequenceMatcher

    def similarity(a, b):
        return SequenceMatcher(None, a, b).ratio()

    df_dedup = df.copy()
    df_dedup["similar_products"] = ""
    df_dedup["is_potential_duplicate"] = False

    # Comparar productos entre tiendas diferentes
    for i, row1 in df.iterrows():
        similar_items = []

        for j, row2 in df.iterrows():
            if i != j and row1["tienda"] != row2["tienda"]:
                sim_score = similarity(
                    row1["nombre_normalizado"], row2["nombre_normalizado"]
                )

                if sim_score >= similarity_threshold:
                    similar_items.append(f"{row2['tienda']}:{row2['nombre'][:30]}...")
                    df_dedup.at[i, "is_potential_duplicate"] = True

        df_dedup.at[i, "similar_products"] = "; ".join(
            similar_items[:3]
        )  # Max 3 similares

    return df_dedup


def extract_text_features_advanced(df: pd.DataFrame) -> pd.DataFrame:
    """Features avanzadas de texto"""

    df_text = df.copy()

    # Características del nombre
    df_text["has_numbers"] = df["nombre"].str.contains(r"\d").astype(int)
    df_text["has_special_chars"] = df["nombre"].str.contains(r"[^\w\s]").astype(int)
    df_text["uppercase_ratio"] = df["nombre"].apply(
        lambda x: sum(1 for c in x if c.isupper()) / len(x) if len(x) > 0 else 0
    )

    # Palabras clave por categoría
    premium_words = ["premium", "gourmet", "select", "especial", "extra", "superior"]
    diet_words = ["light", "diet", "sin azucar", "zero", "bajo en"]
    organic_words = ["organico", "natural", "eco", "verde"]

    df_text["is_premium"] = (
        df["nombre"].str.lower().str.contains("|".join(premium_words)).astype(int)
    )
    df_text["is_diet"] = (
        df["nombre"].str.lower().str.contains("|".join(diet_words)).astype(int)
    )
    df_text["is_organic"] = (
        df["nombre"].str.lower().str.contains("|".join(organic_words)).astype(int)
    )

    return df_text


def create_complete_feature_pipeline(df: pd.DataFrame) -> pd.DataFrame:
    """Pipeline completo de feature engineering"""

    # Aplicar todas las transformaciones en secuencia
    df_processed = extract_advanced_features(df)
    df_processed = extract_seasonal_features(df_processed)
    df_processed = analyze_competitor_products(df_processed)
    df_processed = deduplicate_similar_products(df_processed)
    df_processed = extract_text_features_advanced(df_processed)

    return df_processed
