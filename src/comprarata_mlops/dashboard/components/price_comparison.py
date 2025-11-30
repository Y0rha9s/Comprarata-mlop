"""
Componente de Comparación de Precios - KPIs
CompraRata MLOps Dashboard
"""


import pandas as pd
import plotly.graph_objects as go
import pymysql
import streamlit as st


def get_db_connection():
    import os
    from dotenv import load_dotenv
    
    # Cargar variables de entorno
    load_dotenv()
    
    try:
        conn = pymysql.connect(
            host=os.getenv('DB_HOST', 'comprarata.cl'),
            user=os.getenv('DB_USER', 'comprar1_admin'),
            password=os.getenv('DB_PASSWORD'),
            database=os.getenv('DB_NAME', 'comprar1_webscrapping'),
            charset='utf8mb4'
        )
        return conn
    except Exception as e:
        st.error(f"❌ Error conectando a BD: {e}")
        return None


def get_price_comparison_data():
    """Obtener datos de comparación de precios"""
    conn = get_db_connection()
    if not conn:
        return pd.DataFrame()

    try:
        query = """
        SELECT
            nombre,
            supermercado,
            precio,
            categoria,
            marca,
            fecha_scraping
        FROM productos
        WHERE precio IS NOT NULL
            AND precio > 0
        ORDER BY fecha_scraping DESC, nombre, supermercado
        """

        df = pd.read_sql(query, conn)

        print(f"[DEBUG] Registros cargados desde BD: {len(df)}")

        # ✅ CONVERTIR PRECIO DE DECIMAL A FLOAT
        if not df.empty:
            # Verificar tipo de dato actual
            print(f"[DEBUG] Tipo de dato 'precio' antes: {df['precio'].dtype}")
            print(
                f"[DEBUG] Ejemplo de precio: {df['precio'].iloc[0]} (tipo: {type(df['precio'].iloc[0])})"
            )

            # Convertir Decimal a float directamente
            from decimal import Decimal

            def decimal_to_float(val):
                if val is None:
                    return None
                if isinstance(val, Decimal):
                    return float(val)
                try:
                    return float(val)
                except:
                    return None

            df["precio"] = df["precio"].apply(decimal_to_float)

            print(f"[DEBUG] Tipo de dato 'precio' después: {df['precio'].dtype}")

            # Eliminar filas con precios None/NaN
            before_count = len(df)
            df = df.dropna(subset=["precio"])
            after_count = len(df)

            if before_count != after_count:
                print(
                    f"[DEBUG] Se eliminaron {before_count - after_count} registros con precios inválidos"
                )

            # Filtrar solo precios > 0
            df = df[df["precio"] > 0]

            print(f"[DEBUG] Registros válidos después de limpieza: {len(df)}")

            if not df.empty:
                print(f"[DEBUG] Última fecha: {df['fecha_scraping'].max()}")
                print(
                    f"[DEBUG] Rango de precios: ${df['precio'].min():.0f} - ${df['precio'].max():.0f}"
                )
                print(
                    f"[DEBUG] Supermercados encontrados: {df['supermercado'].unique().tolist()}"
                )
            else:
                print("[DEBUG] ⚠️ DataFrame vacío después de filtros")
        else:
            print("[DEBUG] ⚠️ Query no devolvió resultados")

        return df

    except Exception as e:
        st.error(f"❌ Error en query: {e}")
        import traceback

        print("[ERROR] Traceback completo:")
        print(traceback.format_exc())
        return pd.DataFrame()

    finally:
        # ✅ CERRAR CONEXIÓN SOLO UNA VEZ
        if conn:
            try:
                conn.close()
                print("[DEBUG] Conexión cerrada correctamente")
            except:
                pass


def calculate_kpis(df):
    """Calcular KPIs de comparación - DINÁMICO para cualquier supermercado"""
    if df.empty:
        return None

    kpis = {}

    # Obtener lista de supermercados únicos
    supermercados = df["supermercado"].unique()
    kpis["supermercados"] = supermercados.tolist()
    kpis["num_supermercados"] = len(supermercados)

    # Total productos
    kpis["total_productos"] = len(df)

    # Productos por supermercado
    for super_name in supermercados:
        kpis[f"productos_{super_name}"] = len(df[df["supermercado"] == super_name])

    # Precios promedio por supermercado
    precios_promedio = {}
    for super_name in supermercados:
        avg_price = df[df["supermercado"] == super_name]["precio"].mean()
        precios_promedio[super_name] = avg_price
        kpis[f"precio_promedio_{super_name}"] = avg_price

    # Encontrar el más barato y más caro
    mas_barato = min(precios_promedio.items(), key=lambda x: x[1])
    mas_caro = max(precios_promedio.items(), key=lambda x: x[1])

    kpis["mas_barato"] = mas_barato[0]
    kpis["mas_barato_precio"] = mas_barato[1]
    kpis["mas_caro"] = mas_caro[0]
    kpis["mas_caro_precio"] = mas_caro[1]

    # Diferencia y porcentaje entre más caro y más barato
    kpis["diferencia_promedio"] = mas_caro[1] - mas_barato[1]
    if mas_barato[1] and mas_barato[1] > 0:
        kpis["porcentaje_diferencia"] = (
            (mas_caro[1] - mas_barato[1]) / mas_barato[1]
        ) * 100
    else:
        kpis["porcentaje_diferencia"] = 0.0

    # Ahorro potencial comprando todo en el más barato
    kpis["ahorro_potencial"] = kpis["diferencia_promedio"] * kpis["total_productos"]

    return kpis


def get_top_differences(df, n=10):
    """Obtener productos con mayor diferencia de precio entre supermercados"""
    if df.empty:
        return pd.DataFrame()

    # Pivotar para tener cada supermercado en columnas
    pivot = df.pivot_table(
        index="nombre", columns="supermercado", values="precio", aggfunc="mean"
    ).reset_index()

    # Calcular diferencia entre el más caro y el más barato para cada producto
    supermercados_cols = [col for col in pivot.columns if col != "nombre"]

    if len(supermercados_cols) >= 2:
        # Precio mínimo y máximo por producto
        pivot["precio_min"] = pivot[supermercados_cols].min(axis=1)
        pivot["precio_max"] = pivot[supermercados_cols].max(axis=1)
        pivot["diferencia"] = pivot["precio_max"] - pivot["precio_min"]
        # Evitar división por cero
        pivot["diferencia_pct"] = (
            (pivot["precio_max"] - pivot["precio_min"]) / pivot["precio_min"]
        ) * 100
        pivot.loc[
            (pivot["precio_min"].isna()) | (pivot["precio_min"] <= 0), "diferencia_pct"
        ] = 0

        # Identificar cuál es el más barato por producto
        pivot["mas_barato"] = pivot[supermercados_cols].idxmin(axis=1)
        pivot["mas_caro"] = pivot[supermercados_cols].idxmax(axis=1)

        # Top N con mayor diferencia
        top = pivot.nlargest(n, "diferencia")
        return top

    return pd.DataFrame()


def show_price_comparison_dashboard():
    """Mostrar dashboard completo de comparación de precios"""

    st.title("📊 Dashboard de Comparación de Precios")
    st.markdown("### Comparación entre Supermercados")
    st.markdown("---")

    # Cargar datos
    with st.spinner("Cargando datos..."):
        df = get_price_comparison_data()

    if df.empty:
        st.warning("⚠️ No hay datos disponibles para comparar")
        return

    # Calcular KPIs
    kpis = calculate_kpis(df)

    if not kpis:
        st.error("❌ Error calculando KPIs")
        return

    # ============================================================
    # SECCIÓN 1: KPIs PRINCIPALES
    # ============================================================
    st.header("🎯 KPIs Principales")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "📦 Total Productos",
            f"{kpis['total_productos']:,}",
            help="Total de productos analizados",
        )

    with col2:
        st.metric(
            "🏪 Supermercados",
            f"{kpis['num_supermercados']}",
            help=f"Supermercados: {', '.join(kpis['supermercados'])}",
        )

    with col3:
        st.metric(
            "💰 Más Barato",
            kpis["mas_barato"],
            f"Promedio: ${kpis['mas_barato_precio']:,.0f}",
            help="Supermercado con menor precio promedio",
        )

    # Segunda fila: productos por supermercado (dinámico)
    st.markdown("#### 📊 Productos por Supermercado")

    cols = st.columns(len(kpis["supermercados"]))
    for idx, super_name in enumerate(kpis["supermercados"]):
        with cols[idx]:
            st.metric(
                f"🏪 {super_name}",
                f"{kpis[f'productos_{super_name}']:,}",
                help=f"Productos disponibles en {super_name}",
            )

    st.markdown("---")

    # ============================================================
    # SECCIÓN 2: COMPARACIÓN DE PRECIOS PROMEDIO
    # ============================================================
    st.header("💵 Precios Promedio por Supermercado")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            f"🟢 {kpis['mas_barato']} (Más Barato)",
            f"${kpis['mas_barato_precio']:,.0f}",
            help="Supermercado con menor precio promedio",
        )

    with col2:
        st.metric(
            f"🔴 {kpis['mas_caro']} (Más Caro)",
            f"${kpis['mas_caro_precio']:,.0f}",
            delta=f"+{kpis['porcentaje_diferencia']:.1f}%",
            delta_color="inverse",
            help="Supermercado con mayor precio promedio",
        )

    with col3:
        st.metric(
            "💸 Ahorro Potencial",
            f"${kpis['ahorro_potencial']:,.0f}",
            f"-{kpis['porcentaje_diferencia']:.1f}%",
            help="Ahorro comprando todo en el supermercado más barato",
        )

    # Gráfico de barras comparativo - TODOS los supermercados
    fig_promedio = go.Figure()

    colors = [
        "#E31E24",
        "#00A651",
        "#FF6B00",
        "#0066CC",
        "#9B59B6",
    ]  # Colores para hasta 5 supermercados

    for idx, super_name in enumerate(kpis["supermercados"]):
        precio_avg = kpis[f"precio_promedio_{super_name}"]
        color = colors[idx % len(colors)]

        fig_promedio.add_trace(
            go.Bar(
                name=super_name,
                x=["Precio Promedio"],
                y=[precio_avg],
                marker_color=color,
                text=[f"${precio_avg:,.0f}"],
                textposition="auto",
            )
        )

    fig_promedio.update_layout(
        title="Comparación de Precio Promedio entre Supermercados",
        yaxis_title="Precio (CLP)",
        barmode="group",
        height=400,
    )

    st.plotly_chart(fig_promedio, use_container_width=True)

    st.markdown("---")

    # ============================================================
    # SECCIÓN 3: TOP 10 PRODUCTOS CON MAYOR DIFERENCIA
    # ============================================================
    st.header("🔝 Top 10 Productos con Mayor Diferencia de Precio")

    top_diff = get_top_differences(df, n=10)

    if not top_diff.empty:
        # Preparar columnas para mostrar
        display_cols = [
            "nombre",
            "precio_min",
            "precio_max",
            "diferencia",
            "diferencia_pct",
            "mas_barato",
            "mas_caro",
        ]

        # Renombrar para mejor visualización
        display_df = top_diff[display_cols].copy()
        display_df.columns = [
            "Producto",
            "Precio Mínimo",
            "Precio Máximo",
            "Diferencia",
            "Diferencia %",
            "Más Barato en",
            "Más Caro en",
        ]

        # Tabla de diferencias
        st.dataframe(
            display_df.style.format(
                {
                    "Precio Mínimo": "${:,.0f}",
                    "Precio Máximo": "${:,.0f}",
                    "Diferencia": "${:,.0f}",
                    "Diferencia %": "{:.1f}%",
                }
            ),
            use_container_width=True,
            height=400,
        )

        # Gráfico de barras de diferencias - comparar MIN vs MAX
        fig_diff = go.Figure()

        fig_diff.add_trace(
            go.Bar(
                name="Precio Mínimo",
                x=top_diff["nombre"],
                y=top_diff["precio_min"],
                marker_color="#00A651",
                text=[f"${x:,.0f}" for x in top_diff["precio_min"]],
                textposition="auto",
            )
        )

        fig_diff.add_trace(
            go.Bar(
                name="Precio Máximo",
                x=top_diff["nombre"],
                y=top_diff["precio_max"],
                marker_color="#E31E24",
                text=[f"${x:,.0f}" for x in top_diff["precio_max"]],
                textposition="auto",
            )
        )

        fig_diff.update_layout(
            title="Comparación de Precios - Top 10 Mayores Diferencias",
            xaxis_title="Producto",
            yaxis_title="Precio (CLP)",
            barmode="group",
            height=500,
            xaxis_tickangle=-45,
        )

        st.plotly_chart(fig_diff, use_container_width=True)

    else:
        st.warning("⚠️ No hay suficientes datos para mostrar diferencias")

    st.markdown("---")

    # ============================================================
    # SECCIÓN 4: DISTRIBUCIÓN DE PRECIOS
    # ============================================================
    st.header("📈 Distribución de Precios por Supermercado")

    fig_dist = go.Figure()

    colors = ["#E31E24", "#00A651", "#FF6B00", "#0066CC", "#9B59B6"]

    for idx, super_name in enumerate(kpis["supermercados"]):
        color = colors[idx % len(colors)]
        fig_dist.add_trace(
            go.Box(
                y=df[df["supermercado"] == super_name]["precio"],
                name=super_name,
                marker_color=color,
            )
        )

    fig_dist.update_layout(
        title="Distribución de Precios por Supermercado",
        yaxis_title="Precio (CLP)",
        height=400,
    )

    st.plotly_chart(fig_dist, use_container_width=True)

    # Información adicional
    supermercados_list = ", ".join(kpis["supermercados"])
    st.info(
        f"""
    📊 **Resumen:**
    - **Supermercados analizados:** {supermercados_list}
    - **Total de productos:** {kpis['total_productos']:,}
    - **Más barato:** {kpis['mas_barato']} (${kpis['mas_barato_precio']:,.0f})
    - **Más caro:** {kpis['mas_caro']} (${kpis['mas_caro_precio']:,.0f})
    - **Diferencia promedio:** ${abs(kpis['diferencia_promedio']):,.0f} ({abs(kpis['porcentaje_diferencia']):.1f}%)
    - **Ahorro potencial:** ${kpis['ahorro_potencial']:,.0f} comprando en {kpis['mas_barato']}
    """
    )
