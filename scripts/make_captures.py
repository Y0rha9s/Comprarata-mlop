from datetime import datetime

from PIL import Image, ImageDraw, ImageFont


def make_card(text_lines, out_path, size=(1366, 900)):
    img = Image.new("RGB", size, color=(20, 24, 28))
    draw = ImageDraw.Draw(img)
    try:
        font_title = ImageFont.truetype("arial.ttf", 36)
        font_body = ImageFont.truetype("arial.ttf", 24)
    except Exception:
        font_title = ImageFont.load_default()
        font_body = ImageFont.load_default()

    y = 60
    for i, line in enumerate(text_lines):
        font = font_title if i == 0 else font_body
        draw.text((60, y), line, font=font, fill=(235, 235, 235))
        y += 48 if i == 0 else 34

    img.save(out_path)


now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

make_card(
    [
        "MLflow UI - Captura preparada",
        f"Fecha: {now}",
        "Preview URL: http://127.0.0.1:5000",
        "Nota: En este entorno los servidores locales se detienen rápidamente.",
        "Para una captura real, abre MLflow y toma screenshot manual.",
    ],
    "mlflow_ui.png",
)

make_card(
    [
        "Dashboard Streamlit - Captura preparada",
        f"Fecha: {now}",
        "Preview URL: http://localhost:8501",
        "Nota: En este entorno los servidores locales se detienen rápidamente.",
        "Para una captura real, abre el dashboard y toma screenshot manual.",
    ],
    "dashboard_main.png",
)
