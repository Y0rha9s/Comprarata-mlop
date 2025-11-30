# src/dashboard/components/scraping_charts.py

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


class ScrapingCharts:
    """Componente para gráficos específicos de scraping"""

    def __init__(self, data):
        self.data = data
        self.runs = data.get("runs", [])
        self.sites = data.get("sites", {})
        self.summary = data.get("summary", {})

    def render(self):
        """Renderiza todos los gráficos de scraping"""

        col1, col2 = st.columns(2)

        with col1:
            self._render_products_by_site()
            self._render_scraping_performance()

        with col2:
            self._render_success_rate_by_site()
            self._render_scraping_timeline()

        # Gráfico grande abajo
        st.markdown("---")
        self._render_detailed_metrics()

    def _render_products_by_site(self):
        """Gráfico de productos por sitio"""
        st.markdown("#### 🏪 Productos por Sitio")

        try:
            if not self.runs:
                st.info("No hay datos de runs disponibles")
                return

            # Extraer métricas por sitio de los runs
            site_products = {}
            df_runs = pd.DataFrame(self.runs)

            # Buscar columnas que contengan métricas de productos
            for col in df_runs.columns:
                if (
                    "product" in col.lower() or "scraped" in col.lower()
                ) and "metrics." in col:
                    # Extraer nombre del sitio de la columna (ej: metrics.lider_products)
                    col_parts = col.replace("metrics.", "").split("_")
                    if len(col_parts) > 0:
                        site_name = col_parts[0]

                        # Sumar valores válidos para este sitio
                        valid_values = df_runs[col].dropna()
                        if not valid_values.empty and valid_values.sum() > 0:
                            if site_name not in site_products:
                                site_products[site_name] = []
                            site_products[site_name].extend(valid_values.tolist())

            if site_products:
                # Calcular promedios
                site_avg = {
                    site: np.mean(values) for site, values in site_products.items()
                }

                df_sites = pd.DataFrame(
                    list(site_avg.items()), columns=["Sitio", "Productos"]
                )

                # Filtrar sitios con datos válidos
                df_sites = df_sites[df_sites["Productos"] > 0]

                if not df_sites.empty:
                    fig = px.bar(
                        df_sites,
                        x="Sitio",
                        y="Productos",
                        color="Productos",
                        color_continuous_scale="viridis",
                        title="Promedio de Productos por Sitio",
                    )

                    fig.update_layout(height=300)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No se encontraron datos válidos de productos por sitio")
            else:
                st.info("No se encontraron métricas de productos por sitio")
                # Mostrar debug info
                if self.runs:
                    df_runs = pd.DataFrame(self.runs)
                    product_cols = [
                        col for col in df_runs.columns if "product" in col.lower()
                    ]
                    if product_cols:
                        st.info(f"Columnas encontradas: {product_cols}")

        except Exception as e:
            st.error(f"Error en gráfico de productos por sitio: {str(e)}")
            # Debug info
            if self.runs:
                with st.expander("🔍 Debug - Estructura de datos"):
                    df_runs = pd.DataFrame(self.runs)
                    st.write("Columnas disponibles:", list(df_runs.columns))
                    metric_cols = [col for col in df_runs.columns if "metrics." in col]
                    st.write("Columnas de métricas:", metric_cols[:10])  # Primeras 10

    def _render_success_rate_by_site(self):
        """Gráfico de tasa de éxito por sitio"""
        st.markdown("#### ✅ Tasa de Éxito por Sitio")

        try:
            if not self.runs:
                st.info("No hay datos de runs disponibles")
                return

            # Extraer success rates por sitio
            site_success = {}
            df_runs = pd.DataFrame(self.runs)

            # Buscar columnas de success rate
            for col in df_runs.columns:
                if "success" in col.lower() and "metrics." in col:
                    # Extraer nombre del sitio (ej: metrics.lider_success_rate)
                    col_parts = col.replace("metrics.", "").split("_")
                    if len(col_parts) > 0:
                        site_name = col_parts[0]

                        # Obtener valores válidos
                        valid_values = df_runs[col].dropna()
                        if not valid_values.empty:
                            if site_name not in site_success:
                                site_success[site_name] = []
                            site_success[site_name].extend(valid_values.tolist())

            if site_success:
                # Calcular promedios y filtrar sitios válidos
                site_avg = {}
                for site, values in site_success.items():
                    if values and len(values) > 0:
                        avg_val = np.mean(values)
                        # Convertir a porcentaje si es necesario
                        if avg_val <= 1.0:
                            avg_val *= 100
                        site_avg[site] = avg_val

                if site_avg:
                    df_success = pd.DataFrame(
                        list(site_avg.items()), columns=["Sitio", "Success_Rate"]
                    )

                    # Crear gráfico de pie/donut
                    fig = go.Figure(
                        data=[
                            go.Pie(
                                labels=df_success["Sitio"],
                                values=df_success["Success_Rate"],
                                hole=0.3,
                                textinfo="label+percent",
                                textposition="inside",
                            )
                        ]
                    )

                    fig.update_layout(
                        title="Distribución Success Rate por Sitio",
                        height=300,
                        showlegend=True,
                    )

                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No se encontraron datos válidos de success rate")
            else:
                st.info("No se encontraron métricas de success rate por sitio")
                # Debug info
                if self.runs:
                    df_runs = pd.DataFrame(self.runs)
                    success_cols = [
                        col for col in df_runs.columns if "success" in col.lower()
                    ]
                    if success_cols:
                        st.info(f"Columnas de success encontradas: {success_cols}")

        except Exception as e:
            st.error(f"Error en gráfico de success rate: {str(e)}")
            # Debug más detallado
            if self.runs:
                with st.expander("🔍 Debug - Success Rate"):
                    df_runs = pd.DataFrame(self.runs)
                    success_cols = [
                        col for col in df_runs.columns if "success" in col.lower()
                    ]
                    st.write("Columnas con 'success':", success_cols)
                    if success_cols and len(success_cols) > 0:
                        st.write("Muestra de datos:", df_runs[success_cols].head())

    def _render_scraping_performance(self):
        """Gráfico de performance de scraping"""
        st.markdown("#### ⚡ Performance de Scraping")

        try:
            if not self.runs:
                st.info("No hay datos de runs disponibles")
                return

            # Extraer métricas de tiempo
            time_metrics = {}

            for run in self.runs:
                metrics = run.get("metrics", {})

                # Buscar métricas de tiempo
                for key, value in metrics.items():
                    if "time" in key.lower() or "duration" in key.lower():
                        if "_" in key:
                            site_name = key.split("_")[0]
                            if site_name not in time_metrics:
                                time_metrics[site_name] = []
                            time_metrics[site_name].append(value)

            if time_metrics:
                # Crear box plot para mostrar distribución de tiempos
                fig = go.Figure()

                for site, times in time_metrics.items():
                    fig.add_trace(
                        go.Box(
                            y=times,
                            name=site,
                            boxpoints="all",
                            jitter=0.3,
                            pointpos=-1.8,
                        )
                    )

                fig.update_layout(
                    title="Distribución de Tiempos por Sitio",
                    yaxis_title="Tiempo (segundos)",
                    height=300,
                )

                st.plotly_chart(fig, use_container_width=True)
            else:
                # Mostrar métricas de runs generales
                if len(self.runs) > 0:
                    df_runs = pd.DataFrame(self.runs)
                    if "execution_time" in df_runs.columns:
                        avg_time = df_runs["execution_time"].mean()
                        st.metric("⏱️ Tiempo Promedio", f"{avg_time:.2f}s")
                    else:
                        st.info("No se encontraron métricas de tiempo")

        except Exception as e:
            st.error(f"Error en gráfico de performance: {str(e)}")

    def _render_scraping_timeline(self):
        """Timeline detallado de scraping"""
        st.markdown("#### 📅 Timeline de Scraping")

        try:
            if not self.runs:
                st.info("No hay datos de runs disponibles")
                return

            df_runs = pd.DataFrame(self.runs)

            # Buscar columna de tiempo
            time_col = None
            for col in df_runs.columns:
                if "start_time" in col.lower() or "time" in col.lower():
                    time_col = col
                    break

            if time_col and not df_runs[time_col].empty:
                df_runs["fecha"] = pd.to_datetime(df_runs[time_col])
                df_runs["hora"] = df_runs["fecha"].dt.hour

                # Agrupar por hora del día
                hourly_runs = df_runs.groupby("hora").size().reset_index()
                hourly_runs.columns = ["hora", "cantidad"]

                if not hourly_runs.empty:
                    fig = px.line(
                        hourly_runs,
                        x="hora",
                        y="cantidad",
                        title="Distribución de Runs por Hora",
                        markers=True,
                    )

                    fig.update_traces(
                        line=dict(color="#FB8C00", width=3), marker=dict(size=8)
                    )

                    fig.update_layout(
                        height=300,
                        xaxis_title="Hora del Día",
                        yaxis_title="Cantidad de Runs",
                        xaxis=dict(tickmode="linear", tick0=0, dtick=2),
                    )

                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No hay datos suficientes para el timeline por hora")
            else:
                st.info(
                    f"Runs encontrados: {len(self.runs)} (sin información de tiempo válida)"
                )
                # Mostrar información básica
                st.metric("📊 Total Runs", len(self.runs))

        except Exception as e:
            st.error(f"Error en timeline: {str(e)}")
            # Fallback - mostrar info básica
            if self.runs:
                st.info(f"Total de runs disponibles: {len(self.runs)}")
                with st.expander("🔍 Debug - Timeline"):
                    df_runs = pd.DataFrame(self.runs)
                    time_cols = [
                        col for col in df_runs.columns if "time" in col.lower()
                    ]
                    st.write("Columnas de tiempo encontradas:", time_cols)

    def _render_detailed_metrics(self):
        """Tabla detallada de métricas"""
        st.markdown("#### 📋 Métricas Detalladas por Run")

        try:
            if not self.runs:
                st.info("No hay datos de runs disponibles")
                return

            # Crear tabla con métricas más importantes
            table_data = []
            df_runs = pd.DataFrame(self.runs)

            # Buscar columnas importantes
            time_col = None
            duration_col = None
            status_col = None

            for col in df_runs.columns:
                if "start_time" in col.lower() or "time" in col.lower():
                    time_col = col
                elif "duration" in col.lower() or "execution_time" in col.lower():
                    duration_col = col
                elif "status" in col.lower():
                    status_col = col

            # Tomar últimos 10 runs
            recent_runs = df_runs.tail(10)

            for i, (idx, run) in enumerate(recent_runs.iterrows()):
                row = {
                    "Run": f"Run {i+1}",
                    "Tiempo": "N/A",
                    "Duración": "N/A",
                    "Estado": "unknown",
                }

                # Llenar datos si están disponibles
                if time_col and not pd.isna(run[time_col]):
                    try:
                        time_val = pd.to_datetime(run[time_col])
                        row["Tiempo"] = time_val.strftime("%Y-%m-%d %H:%M")
                    except:
                        row["Tiempo"] = str(run[time_col])[:16]

                if duration_col and not pd.isna(run[duration_col]):
                    try:
                        row["Duración"] = f"{float(run[duration_col]):.2f}s"
                    except:
                        row["Duración"] = str(run[duration_col])

                if status_col and not pd.isna(run[status_col]):
                    row["Estado"] = str(run[status_col])

                # Buscar métricas de productos y success rate
                total_products = 0
                success_rates = []

                for col in df_runs.columns:
                    if "product" in col.lower() and "metrics." in col:
                        if not pd.isna(run[col]) and isinstance(run[col], (int, float)):
                            total_products += run[col]
                    elif "success" in col.lower() and "metrics." in col:
                        if not pd.isna(run[col]) and isinstance(run[col], (int, float)):
                            success_rates.append(run[col])

                row["Productos"] = int(total_products) if total_products > 0 else 0
                if success_rates:
                    avg_success = np.mean(success_rates)
                    # Convertir a porcentaje si es necesario
                    if avg_success <= 1.0:
                        avg_success *= 100
                    row["Success Rate"] = f"{avg_success:.1f}%"
                else:
                    row["Success Rate"] = "N/A"

                table_data.append(row)

            if table_data:
                df_table = pd.DataFrame(table_data)

                # Mostrar tabla con formato
                st.dataframe(df_table, use_container_width=True, hide_index=True)
            else:
                st.info("No hay datos suficientes para la tabla")

        except Exception as e:
            st.error(f"Error creando tabla de métricas: {str(e)}")

            # Mostrar datos raw para debug
            with st.expander("🔍 Datos Raw para Debug"):
                if self.runs:
                    df_runs = pd.DataFrame(self.runs)
                    st.write("Forma del DataFrame:", df_runs.shape)
                    st.write("Columnas disponibles:", list(df_runs.columns))
                    if not df_runs.empty:
                        st.write("Muestra de datos:")
                        # Mostrar solo primeras columnas para no saturar
                        sample_cols = list(df_runs.columns)[:10]
                        st.dataframe(df_runs[sample_cols].head(2))
                else:
                    st.write("No hay runs disponibles")
