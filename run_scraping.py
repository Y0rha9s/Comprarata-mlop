"""
Script para ejecutar scraping automático en Render Cron Job
"""
import sys
from pathlib import Path
from datetime import datetime

# Agregar src al path
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path / "src"))

print("=" * 60)
print(f"🚀 SCRAPING AUTOMÁTICO - {datetime.now()}")
print("=" * 60)

try:
    from kedro.framework.session import KedroSession
    from kedro.framework.startup import bootstrap_project
    
    # Bootstrap del proyecto
    print("\n📦 Inicializando Kedro...")
    bootstrap_project(project_path)
    
    # Ejecutar pipeline de scraping
    print("\n🕷️ Ejecutando scrapers...")
    with KedroSession.create(project_path=project_path) as session:
        session.run(pipeline_name="scraping")
    
    print("\n✅ SCRAPING COMPLETADO EXITOSAMENTE")
    print("=" * 60)

except Exception as e:
    print(f"\n❌ ERROR EN SCRAPING: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)