# Comandos

para emepzar necesitamos crear un entorno virtual estos e ahce cone l comando

python -m venv venv

luego nos traladamos a la ruta

venv\Scripts\activate

luego isntalamos neustras dependendias

pip install kedro mlflow pandas beautifulsoup4 requests mysql-connector-python fake-useragent fastapi uvicorn scikit-learn

crear carpeta mlflow

mkdir mlflow_tracking

inciar servidor
mlflow server --backend-store-uri sqlite:///mlflow_tracking/mlflow.db --default-artifact-root ./mlflow_tracking/artifacts --host 127.0.0.1 --port 5000
