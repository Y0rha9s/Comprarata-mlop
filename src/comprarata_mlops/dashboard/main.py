# src/dashboard/main.py
import sys
from pathlib import Path

import streamlit as st

# Configurar imports para Streamlit

# Añadir el directorio padre al path para imports
current_dir = Path(__file__).parent
parent_dir = current_dir.parent
sys.path.insert(0, str(parent_dir))

# Imports absolutos
from dashboard.components.metrics_overview import MetricsOverview
from dashboard.components.price_comparison import show_price_comparison_dashboard
from dashboard.components.quality_charts import QualityCharts
from dashboard.components.scraping_charts import ScrapingCharts
from dashboard.utils.data_loader import DashboardDataLoader

# Configuración de página
st.set_page_config(
    page_title="CompraRata MLOps Dashboard",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS personalizado
st.markdown(
    """
<style>
.main-header {
    font-size: 2.5rem;
    font-weight: 700;
    color: #1E88E5;
    text-align: center;
    margin-bottom: 2rem;
}
.metric-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1rem;
    border-radius: 10px;
    color: white;
    text-align: center;
    margin: 0.5rem 0;
}
.status-online {
    color: #4CAF50;
    font-weight: bold;
}
.status-offline {
    color: #F44336;
    font-weight: bold;
}
.sidebar-header {
    font-size: 1.2rem;
    font-weight: 600;
    color: #1976D2;
    margin: 1rem 0 0.5rem 0;
}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(ttl=300)  # Cache por 5 minutos
def load_dashboard_data():
    """Carga los datos del dashboard con cache - usa métodos existentes"""
    loader = DashboardDataLoader()

    try:
        # Métodos que SÍ existen en tu DashboardDataLoader
        data = {
            "health": loader.health_check(),
            "summary": loader.get_scraping_summary(),
            "runs": [],  # Inicializar vacío
            "sites": {},  # No existe el método, usar vacío
            "products": {},  # No existe el método, usar vacío
        }

        # Obtener runs usando el método correcto que retorna DataFrame
        try:
            runs_df = loader.get_recent_runs(days=7)
            if not runs_df.empty:
                # Convertir DataFrame a lista de diccionarios para el dashboard
                data["runs"] = runs_df.to_dict("records")
        except Exception as e:
            print(f"Error obteniendo runs: {e}")
            data["runs"] = []

        return data

    except Exception as e:
        st.error(f"Error cargando datos: {str(e)}")
        # Retornar estructura mínima en caso de error
        return {
            "health": {"error": str(e)},
            "summary": {"error": str(e)},
            "runs": [],
            "sites": {},
            "products": {},
        }


def main():
    """Función principal del dashboard"""

    # Header
    st.markdown(
        '<h1 class="main-header">🛒 CompraRata MLOps Dashboard</h1>',
        unsafe_allow_html=True,
    )

    # Sidebar
    with st.sidebar:
        st.markdown(
            '<div class="sidebar-header">⚙️ Configuración</div>', unsafe_allow_html=True
        )

        # Controles de tiempo
        days_back = st.selectbox(
            "Período de análisis",
            options=[1, 3, 7, 14, 30],
            index=2,
            help="Días hacia atrás para analizar",
        )

        # Auto-refresh
        auto_refresh = st.checkbox("Auto-refresh (30s)", value=False)
        if auto_refresh:
            st.rerun()

        # Botón de refresh manual
        if st.button("🔄 Actualizar datos"):
            st.cache_data.clear()
            st.rerun()

    # Cargar datos
    try:
        with st.spinner("Cargando datos del dashboard..."):
            data = load_dashboard_data()

        # Status general
        col1, col2 = st.columns([3, 1])

        with col1:
            st.markdown("## 📊 Estado del Sistema")

        with col2:
            health = data["health"]
            if health["mlflow_accessible"] and health["database_accessible"]:
                st.markdown(
                    '<div class="status-online">🟢 Sistema Online</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="status-offline">🔴 Sistema con Issues</div>',
                    unsafe_allow_html=True,
                )

        # Métricas principales
        st.markdown("### 📈 Métricas Principales")
        metrics_overview = MetricsOverview(data)
        metrics_overview.render()

        # Tabs principales
        tab1, tab2, tab3, tab4, tab5 = st.tabs(
            [
                "📊 Overview",
                "🕷️ Scraping",
                "✅ Calidad",
                "🔧 Sistema",
                "💰 Comparación Precios",
            ]
        )

        with tab1:
            # Overview general
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("#### 🎯 Resumen General")
                summary = data["summary"]

                st.metric(
                    "Total Productos (MLflow)",
                    f"{int(summary.get('total_products_mlflow', 0)):,}",
                    delta=None,
                )

                st.metric(
                    "Total Productos (BD)",
                    f"{int(summary.get('total_products_db', 0)):,}",
                    delta=None,
                )

                st.metric(
                    "Tasa Éxito Promedio",
                    f"{float(summary.get('avg_success_rate', 0)):.1f}%",
                    delta=None,
                )

            with col2:
                st.markdown("#### ⏱️ Última Actualización")
                st.info(
                    f"**Última actualización:** {summary.get('last_update', 'N/A')}"
                )
                st.info(f"**Total runs:** {summary.get('total_runs', 0)}")
                st.info(f"**Estado BD:** {summary.get('db_status', 'Desconocido')}")

        with tab2:
            # Gráficos de scraping
            st.markdown("### 🕷️ Análisis de Scraping")
            scraping_charts = ScrapingCharts(data)
            scraping_charts.render()

        with tab3:
            # Calidad de datos
            st.markdown("### ✅ Calidad de Datos")
            quality_charts = QualityCharts(data)
            quality_charts.render()

        with tab4:
            # Información del sistema
            st.markdown("### 🔧 Estado del Sistema")

            col1, col2 = st.columns(2)

            with col1:
                st.markdown("#### MLflow Status")
                health = data["health"]

                if health["mlflow_accessible"]:
                    st.success("✅ MLflow accesible")
                    st.info(f"Detalles: {health['details']['mlflow']}")
                else:
                    st.error("❌ MLflow no accesible")

                if health["recent_runs"]:
                    st.success("✅ Runs recientes encontrados")
                    st.info(f"Runs: {health['details']['runs']}")
                else:
                    st.warning("⚠️ No hay runs recientes")

            with col2:
                st.markdown("#### Base de Datos Status")

                if health["database_accessible"]:
                    st.success("✅ Base de datos accesible")
                    st.info(f"Detalles: {health['details']['database']}")
                else:
                    st.error("❌ Base de datos no accesible")
                    st.info(f"Error: {health['details']['database']}")

            # Información adicional del sistema
            st.markdown("#### 📋 Información Adicional")

            # Mostrar datos raw para debug
            with st.expander("🔍 Datos Raw (Debug)"):
                st.json(data["health"])
                st.json(data["summary"])

        with tab5:
            # Dashboard de comparación de precios
            st.markdown("### 💰 Comparación de Precios")
            show_price_comparison_dashboard()

    except Exception as e:
        st.error(f"Error cargando el dashboard: {str(e)}")
        st.exception(e)

    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: #666; padding: 1rem;'>"
        "CompraRata MLOps Dashboard | Actualizado automáticamente</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
