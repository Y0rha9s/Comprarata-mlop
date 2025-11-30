"""
CompraRata MLOps - Aplicación Principal
Punto de entrada para producción
"""
from fastapi import FastAPI
from fastapi.responses import RedirectResponse, HTMLResponse

app = FastAPI(
    title="CompraRata MLOps",
    description="Sistema de comparación de precios de supermercados chilenos",
    version="1.0.0"
)

@app.get("/")
async def root():
    """Página principal"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>CompraRata MLOps</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 800px;
                margin: 50px auto;
                padding: 20px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
            }
            .container {
                background: rgba(255,255,255,0.1);
                padding: 40px;
                border-radius: 10px;
                backdrop-filter: blur(10px);
            }
            h1 { font-size: 3em; margin-bottom: 20px; }
            .services {
                display: grid;
                gap: 20px;
                margin-top: 30px;
            }
            .service {
                background: rgba(255,255,255,0.2);
                padding: 20px;
                border-radius: 8px;
                text-decoration: none;
                color: white;
                transition: transform 0.2s;
            }
            .service:hover {
                transform: scale(1.05);
                background: rgba(255,255,255,0.3);
            }
            .service h2 { margin: 0 0 10px 0; }
            .service p { margin: 0; opacity: 0.9; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🛒 CompraRata MLOps</h1>
            <p>Sistema de web scraping y análisis de precios de supermercados</p>
            
            <div class="services">
                <a href="/dashboard" class="service">
                    <h2>📊 Dashboard</h2>
                    <p>Comparación de precios entre supermercados</p>
                </a>
                
                <a href="/mlflow" class="service">
                    <h2>🔬 MLflow</h2>
                    <p>Tracking de experimentos y modelos ML</p>
                </a>
                
                <a href="/health" class="service">
                    <h2>💚 Health Check</h2>
                    <p>Estado del sistema</p>
                </a>
            </div>
            
            <div style="margin-top: 40px; opacity: 0.7; font-size: 0.9em;">
                <p>Supermercados: Lider, Santa Isabel, Unimarc</p>
                <p>Productos scraped: 105+</p>
            </div>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/health")
async def health_check():
    """Health check para Render"""
    return {
        "status": "healthy",
        "service": "CompraRata MLOps",
        "version": "1.0.0",
        "supermercados": ["Lider", "Santa Isabel", "Unimarc"]
    }

@app.get("/dashboard")
async def redirect_dashboard():
    """Información sobre dashboard"""
    return {
        "message": "Dashboard disponible en servicio separado",
        "url": "Ver configuración de Render para URL del dashboard"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)