# src/dashboard/components/metrics_overview.py

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st


class MetricsOverview:
    """Componente para mostrar métricas generales del sistema"""

    def __init__(self, data):
        self.data = data
        self.summary = data.get("summary", {})
        self.health = data.get("health", {})
        self.products = data.get("products", {})
        self.runs = data.get("runs", [])

    def render(self):
        """Renderiza el componente de métricas overview"""

        # Métricas principales en cards
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            self._render_metric_card(
                "🛒 Productos Total",
                f"{int(self.summary.get('total_products_mlflow', 0)):,}",
                "productos únicos",
                color="#1E88E5",
            )

        with col2:
            self._render_metric_card(
                "📊 Tasa de Éxito",
                f"{float(self.summary.get('avg_success_rate', 0)):.1f}%",
                "promedio scraping",
                color="#43A047",
            )

        with col3:
            self._render_metric_card(
                "🏃 Runs Totales",
                f"{int(self.summary.get('total_runs', 0)):,}",
                "ejecuciones",
                color="#FB8C00",
            )

        with col4:
            # Status general
            if self.health.get("mlflow_accessible") and self.health.get(
                "database_accessible"
            ):
                status = "🟢 Online"
                color = "#43A047"
            else:
                status = "🔴 Issues"
                color = "#E53935"

            self._render_metric_card(
                "⚡ Estado Sistema", status, "conectividad", color=color
            )

        st.markdown("---")

        # Gráficos de tendencias
        if self.runs:
            col1, col2 = st.columns(2)

            with col1:
                self._render_runs_timeline()

            with col2:
                self._render_success_rate_trend()

    def _render_metric_card(self, title, value, subtitle, color="#1E88E5"):
        """Renderiza una tarjeta de métrica"""
        st.markdown(
            f"""
        <div style="
            background: linear-gradient(135deg, {color}22 0%, {color}11 100%);
            border-left: 4px solid {color};
            padding: 1rem;
            border-radius: 8px;
            margin: 0.5rem 0;
        ">
            <h4 style="margin: 0; color: {color}; font-size: 0.9rem;">{title}</h4>
            <h2 style="margin: 0.2rem 0; color: #333; font-weight: 700;">{value}</h2>
            <p style="margin: 0; color: #666; font-size: 0.8rem;">{subtitle}</p>
        </div>
        """,
            unsafe_allow_html=True,
        )

    def _render_runs_timeline(self):
        """Gráfico de timeline de runs"""
        st.markdown("#### 📈 Timeline de Ejecuciones")

        if not self.runs:
            st.info("No hay datos de runs disponibles")
            return

        try:
            # Procesar datos de runs (pueden venir de DataFrame convertido)
            df_runs = pd.DataFrame(self.runs)

            # Buscar columna de tiempo - puede ser 'start_time' o similar
            time_col = None
            for col in df_runs.columns:
                if "start_time" in col.lower() or "time" in col.lower():
                    time_col = col
                    break

            if time_col and not df_runs[time_col].empty:
                df_runs["fecha"] = pd.to_datetime(df_runs[time_col])
                df_runs["hora"] = df_runs["fecha"].dt.strftime("%H:%M")

                # Agrupar por día
                daily_runs = (
                    df_runs.groupby(df_runs["fecha"].dt.date).size().reset_index()
                )
                daily_runs.columns = ["fecha", "cantidad"]

                # Crear gráfico
                fig = px.bar(
                    daily_runs,
                    x="fecha",
                    y="cantidad",
                    title="Runs por Día",
                    color="cantidad",
                    color_continuous_scale="Blues",
                )

                fig.update_layout(
                    height=300,
                    showlegend=False,
                    xaxis_title="Fecha",
                    yaxis_title="Cantidad de Runs",
                )

                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info(
                    f"Runs encontrados: {len(self.runs)} (sin información de tiempo)"
                )

        except Exception as e:
            st.error(f"Error creando timeline: {str(e)}")
            # Mostrar información básica como fallback
            st.info(f"Runs totales: {len(self.runs)}")

    def _render_success_rate_trend(self):
        """Gráfico de tendencia de tasa de éxito"""
        st.markdown("#### ✅ Tendencia Tasa de Éxito")

        if not self.runs:
            st.info("No hay datos de runs disponibles")
            return

        try:
            # Procesar datos de runs para extraer métricas
            df_runs = pd.DataFrame(self.runs)

            # Buscar columnas de métricas (pueden ser 'metrics.algo' del DataFrame)
            success_rates = []
            dates = []

            # Buscar columna de tiempo
            time_col = None
            for col in df_runs.columns:
                if "start_time" in col.lower() or "time" in col.lower():
                    time_col = col
                    break

            if time_col:
                for _, run in df_runs.iterrows():
                    # Buscar métricas de success rate en las columnas
                    run_success_rates = []

                    for col in df_runs.columns:
                        if "success" in col.lower() and isinstance(
                            run[col], (int, float)
                        ):
                            if not pd.isna(run[col]):
                                run_success_rates.append(run[col])

                    if run_success_rates and not pd.isna(run[time_col]):
                        avg_rate = np.mean(run_success_rates)
                        success_rates.append(avg_rate)
                        dates.append(pd.to_datetime(run[time_col]))

                if success_rates:
                    df_success = pd.DataFrame(
                        {"fecha": dates, "success_rate": success_rates}
                    ).sort_values("fecha")

                    # Crear gráfico de línea
                    fig = px.line(
                        df_success,
                        x="fecha",
                        y="success_rate",
                        title="Evolución Tasa de Éxito",
                        markers=True,
                    )

                    fig.update_traces(
                        line=dict(color="#43A047", width=3),
                        marker=dict(size=8, color="#43A047"),
                    )

                    fig.update_layout(
                        height=300,
                        xaxis_title="Fecha",
                        yaxis_title="Tasa de Éxito (%)",
                        yaxis=dict(range=[0, 100]),
                    )

                    # Añadir línea de referencia
                    fig.add_hline(
                        y=80,
                        line_dash="dash",
                        line_color="orange",
                        annotation_text="Meta: 80%",
                    )

                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No se encontraron métricas de success rate válidas")
            else:
                st.info("No se encontró información temporal en los runs")

        except Exception as e:
            st.error(f"Error creando gráfico de success rate: {str(e)}")
            # Mostrar datos disponibles como fallback
            if self.runs:
                st.info(f"Datos disponibles: {len(self.runs)} runs")
                with st.expander("🔍 Ver estructura de datos"):
                    df_runs = pd.DataFrame(self.runs)
                    st.write("Columnas disponibles:", list(df_runs.columns))
                    if not df_runs.empty:
                        st.write("Muestra de datos:", df_runs.head(2))
