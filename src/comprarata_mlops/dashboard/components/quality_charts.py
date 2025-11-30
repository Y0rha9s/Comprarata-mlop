# src/dashboard/components/quality_charts.py
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


class QualityCharts:
    """Componente para gráficos de calidad de datos"""

    def __init__(self, data):
        self.data = data
        self.runs = data.get("runs", [])
        self.summary = data.get("summary", {})
        self.products = data.get("products", {})

    def render(self):
        """Renderiza todos los gráficos de calidad"""

        col1, col2 = st.columns(2)

        with col1:
            self._render_data_quality_score()
            self._render_error_analysis()

        with col2:
            self._render_data_completeness()
            self._render_quality_trends()

        # Análisis detallado
        st.markdown("---")
        self._render_quality_summary()

    def _render_data_quality_score(self):
        """Score general de calidad de datos"""
        st.markdown("#### 🎯 Score de Calidad General")

        try:
            # Calcular score basado en métricas disponibles - convertir a números
            mlflow_products = int(self.summary.get("total_products_mlflow", 0))
            db_products = int(self.summary.get("total_products_db", 0))
            success_rate = float(self.summary.get("avg_success_rate", 0))

            # Score simple basado en éxito y consistencia
            consistency_score = 0
            if mlflow_products > 0 and db_products > 0:
                consistency_score = min(db_products / mlflow_products, 1.0) * 100

            # Score combinado
            quality_score = success_rate * 0.6 + consistency_score * 0.4

            # Crear gauge chart
            fig = go.Figure(
                go.Indicator(
                    mode="gauge+number+delta",
                    value=quality_score,
                    domain={"x": [0, 1], "y": [0, 1]},
                    title={"text": "Calidad General (%)"},
                    delta={"reference": 80},
                    gauge={
                        "axis": {"range": [None, 100]},
                        "bar": {"color": "darkblue"},
                        "steps": [
                            {"range": [0, 50], "color": "lightgray"},
                            {"range": [50, 80], "color": "gray"},
                        ],
                        "threshold": {
                            "line": {"color": "red", "width": 4},
                            "thickness": 0.75,
                            "value": 90,
                        },
                    },
                )
            )

            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)

            # Mostrar interpretación
            if quality_score >= 90:
                st.success(f"🟢 Excelente calidad: {quality_score:.1f}%")
            elif quality_score >= 70:
                st.warning(f"🟡 Buena calidad: {quality_score:.1f}%")
            else:
                st.error(f"🔴 Calidad mejorable: {quality_score:.1f}%")

        except Exception as e:
            st.error(f"Error calculando score de calidad: {str(e)}")
            st.info("Usando datos por defecto...")

            # Mostrar métrica simple
            success_rate = self.summary.get("avg_success_rate", 0)
            st.metric("📊 Tasa de Éxito", f"{success_rate:.1f}%")

    def _render_data_completeness(self):
        """Análisis de completitud de datos"""
        st.markdown("#### 📊 Completitud de Datos")

        try:
            # Analizar completitud basada en métricas - convertir a números
            mlflow_products = int(self.summary.get("total_products_mlflow", 0))
            db_products = int(self.summary.get("total_products_db", 0))

            completeness_data = {
                "MLflow": mlflow_products,
                "Base de Datos": db_products,
                "Diferencia": abs(mlflow_products - db_products),
            }

            # Crear gráfico de barras comparativo
            categories = list(completeness_data.keys())
            values = list(completeness_data.values())

            fig = go.Figure(
                data=[
                    go.Bar(
                        x=categories,
                        y=values,
                        marker_color=["#1E88E5", "#43A047", "#E53935"],
                        text=values,
                        textposition="auto",
                    )
                ]
            )

            fig.update_layout(
                title="Completitud de Datos por Fuente",
                yaxis_title="Cantidad de Productos",
                height=300,
            )

            st.plotly_chart(fig, use_container_width=True)

            # Análisis de sincronización
            if mlflow_products > 0 and db_products > 0:
                sync_rate = (
                    min(mlflow_products, db_products)
                    / max(mlflow_products, db_products)
                ) * 100
                st.metric("🔄 Sincronización", f"{sync_rate:.1f}%")

        except Exception as e:
            st.error(f"Error en análisis de completitud: {str(e)}")

    def _render_error_analysis(self):
        """Análisis de errores"""
        st.markdown("#### ⚠️ Análisis de Errores")

        try:
            if not self.runs:
                st.info("No hay datos de runs para analizar errores")
                return

            # Analizar errores en runs
            error_count = 0
            success_count = 0
            failed_sites = []

            for run in self.runs:
                status = run.get("status", "unknown")
                if status.lower() in ["failed", "error", "killed"]:
                    error_count += 1
                elif status.lower() in ["finished", "success", "completed"]:
                    success_count += 1

                # Analizar métricas de éxito por sitio
                metrics = run.get("metrics", {})
                for key, value in metrics.items():
                    if "success" in key.lower() and isinstance(value, (int, float)):
                        if value < 50:  # Menos del 50% de éxito
                            site_name = key.split("_")[0]
                            if site_name not in failed_sites:
                                failed_sites.append(site_name)

            # Crear gráfico de errores
            error_data = {"Exitosos": success_count, "Con Errores": error_count}

            if error_count > 0 or success_count > 0:
                fig = px.pie(
                    values=list(error_data.values()),
                    names=list(error_data.keys()),
                    title="Distribución de Resultados",
                    color_discrete_map={
                        "Exitosos": "#43A047",
                        "Con Errores": "#E53935",
                    },
                )

                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)

                # Mostrar sitios problemáticos
                if failed_sites:
                    st.warning(f"⚠️ Sitios con issues: {', '.join(failed_sites)}")
            else:
                st.info("No hay suficientes datos para análisis de errores")

        except Exception as e:
            st.error(f"Error en análisis de errores: {str(e)}")

    def _render_quality_trends(self):
        """Tendencias de calidad en el tiempo"""
        st.markdown("#### 📈 Tendencias de Calidad")

        try:
            if not self.runs:
                st.info("No hay datos de runs para tendencias")
                return

            df_runs = pd.DataFrame(self.runs)

            if "start_time" in df_runs.columns:
                df_runs["fecha"] = pd.to_datetime(df_runs["start_time"])

                # Calcular métricas de calidad por run
                quality_scores = []
                dates = []

                for _, run in df_runs.iterrows():
                    metrics = run.get("metrics", {})

                    # Calcular score de calidad para este run
                    success_rates = []
                    for key, value in metrics.items():
                        if "success" in key.lower() and isinstance(value, (int, float)):
                            success_rates.append(value)

                    if success_rates:
                        # avg_success = np.mean(success_rates)
                        avg_success = (
                            sum(success_rates) / len(success_rates)
                            if success_rates
                            else 0
                        )
                        quality_scores.append(avg_success)
                        dates.append(run["fecha"])

                if quality_scores:
                    trend_df = pd.DataFrame(
                        {"fecha": dates, "calidad": quality_scores}
                    ).sort_values("fecha")

                    # Crear gráfico de tendencia
                    fig = px.line(
                        trend_df,
                        x="fecha",
                        y="calidad",
                        title="Evolución de la Calidad",
                        markers=True,
                    )

                    fig.update_traces(
                        line=dict(color="#9C27B0", width=3), marker=dict(size=8)
                    )

                    # Añadir banda de calidad objetivo
                    fig.add_hline(
                        y=80,
                        line_dash="dash",
                        line_color="green",
                        annotation_text="Objetivo: 80%",
                    )

                    fig.update_layout(
                        height=300,
                        yaxis_title="Score de Calidad (%)",
                        yaxis=dict(range=[0, 100]),
                    )

                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No se pudieron calcular tendencias de calidad")
            else:
                st.info("No hay información temporal para tendencias")

        except Exception as e:
            st.error(f"Error en tendencias de calidad: {str(e)}")

    def _render_quality_summary(self):
        """Resumen detallado de calidad"""
        st.markdown("#### 📋 Resumen Detallado de Calidad")

        # Convertir valores a números al inicio para evitar errores de tipo
        mlflow_products = int(self.summary.get("total_products_mlflow", 0))
        db_products = int(self.summary.get("total_products_db", 0))
        success_rate = float(self.summary.get("avg_success_rate", 0))
        total_runs = int(self.summary.get("total_runs", 0))
        db_status = str(self.summary.get("db_status", "unknown"))

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("##### 🎯 Métricas Principales")

            if mlflow_products > 0:
                st.metric("Productos MLflow", f"{mlflow_products:,}")
            if db_products > 0:
                st.metric("Productos BD", f"{db_products:,}")

            # Calcular sincronización
            if mlflow_products > 0 and db_products > 0:
                sync_rate = (
                    min(mlflow_products, db_products)
                    / max(mlflow_products, db_products)
                ) * 100
                st.metric("Sincronización", f"{sync_rate:.1f}%")

        with col2:
            st.markdown("##### ⚡ Performance")

            st.metric("Success Rate Global", f"{success_rate:.1f}%")
            st.metric("Total Ejecuciones", total_runs)

            status_color = "🟢" if db_status == "online" else "🔴"
            st.metric("Estado BD", f"{status_color} {db_status}")

        with col3:
            st.markdown("##### 🕒 Temporal")

            last_update = str(self.summary.get("last_update", "N/A"))
            st.info(f"**Última actualización:**\n{last_update}")

            if self.runs:
                try:
                    # Buscar el run más reciente de forma segura
                    df_runs = pd.DataFrame(self.runs)

                    # Buscar columna de tiempo
                    time_col = None
                    for col in df_runs.columns:
                        if "start_time" in col.lower() or "time" in col.lower():
                            time_col = col
                            break

                    if time_col and not df_runs[time_col].empty:
                        # Obtener el valor más reciente
                        latest_time_val = df_runs[time_col].max()

                        # Convertir a datetime de forma segura
                        if pd.isna(latest_time_val):
                            st.info("⚠️ Sin timestamp válido")
                        else:
                            try:
                                # Si es timestamp de pandas, convertir
                                if isinstance(latest_time_val, pd.Timestamp):
                                    run_time = latest_time_val.to_pydatetime()
                                # Si es número (milisegundos), convertir
                                elif isinstance(latest_time_val, (int, float)):
                                    # Asumir que está en milisegundos si es muy grande
                                    if latest_time_val > 1e10:
                                        run_time = datetime.fromtimestamp(
                                            latest_time_val / 1000
                                        )
                                    else:
                                        run_time = datetime.fromtimestamp(
                                            latest_time_val
                                        )
                                # Si es string, parsear
                                else:
                                    run_time = pd.to_datetime(
                                        latest_time_val
                                    ).to_pydatetime()

                                # Calcular diferencia de tiempo
                                time_diff = datetime.now() - run_time

                                if time_diff.total_seconds() < 3600:  # Menos de 1 hora
                                    st.success("✅ Datos recientes")
                                elif (
                                    time_diff.total_seconds() < 86400
                                ):  # Menos de 1 día
                                    st.warning("⚠️ Datos de hoy")
                                else:
                                    st.error("🔴 Datos antiguos")

                            except Exception as e:
                                st.info(f"⚠️ Error procesando tiempo: {str(e)[:30]}...")
                    else:
                        st.info("⚠️ Sin información temporal")

                except Exception as e:
                    st.info(f"⚠️ Error analizando runs: {str(e)[:30]}...")
            else:
                st.info("⚠️ Sin runs disponibles")

        # Recomendaciones
        st.markdown("---")
        st.markdown("##### 💡 Recomendaciones")

        recommendations = []

        if success_rate < 80:
            recommendations.append(
                "🔧 Revisar y optimizar scrapers con baja tasa de éxito"
            )

        if mlflow_products > 0 and db_products == 0:
            recommendations.append("🔗 Verificar sincronización con base de datos")

        if not self.runs:
            recommendations.append(
                "📊 Ejecutar pipeline de scraping para generar datos"
            )

        if db_status != "online":
            recommendations.append("🔌 Verificar conexión a base de datos")

        if not recommendations:
            recommendations.append("✅ Sistema funcionando correctamente")

        for rec in recommendations:
            st.info(rec)
