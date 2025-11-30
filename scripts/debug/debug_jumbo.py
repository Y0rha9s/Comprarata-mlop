import sys

import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

# Agregar path para imports si necesario
sys.path.append("src")


def investigate_jumbo():
    """Investigar estructura de Jumbo.cl"""

    print("🔍 INVESTIGANDO ESTRUCTURA DE JUMBO.CL...")

    url = "https://www.jumbo.cl/despensa"
    ua = UserAgent()

    try:
        response = requests.get(
            url,
            headers={
                "User-Agent": ua.random,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "es-CL,es;q=0.8,en;q=0.6",
            },
            timeout=15,
        )

        soup = BeautifulSoup(response.content, "html.parser")

        print(f"📄 Título: {soup.title.string if soup.title else 'Sin título'}")
        print(f"📊 Tamaño página: {len(response.content)} bytes")
        print(f"✅ Status code: {response.status_code}")

        # 1. Buscar divs con clases que contengan "product"
        product_divs = soup.find_all(
            "div", class_=lambda x: x and "product" in x.lower()
        )
        print(f"\n🔍 Divs con 'product': {len(product_divs)}")

        # 2. Buscar otros patrones comunes
        patterns = ["item", "card", "tile", "grid", "shelf"]
        for pattern in patterns:
            elements = soup.find_all(class_=lambda x: x and pattern in x.lower())
            if elements:
                print(f"✅ Patrón '{pattern}': {len(elements)} elementos")
                # Mostrar algunas clases encontradas
                classes = [elem.get("class", []) for elem in elements[:3]]
                print(f"   Clases ejemplo: {classes}")

        # 3. Buscar scripts con datos JSON
        scripts = soup.find_all("script")
        print(f"\n🔧 Scripts totales: {len(scripts)}")

        for i, script in enumerate(scripts):
            if script.string:
                script_text = script.string.lower()
                if any(
                    keyword in script_text
                    for keyword in ["product", "item", "price", "nombre"]
                ):
                    print(f"🎯 Script {i} contiene datos: {script.string[:150]}...")

        # 4. Buscar meta tags o datos estructurados
        meta_tags = soup.find_all(
            "meta", property=lambda x: x and "product" in x.lower()
        )
        print(f"\n📋 Meta tags con 'product': {len(meta_tags)}")

        # 5. Buscar elementos con data-* attributes
        data_elements = soup.find_all(attrs={"data-product": True})
        print(f"📊 Elementos con data-product: {len(data_elements)}")

        # 6. Buscar por atributos de precios
        price_elements = soup.find_all(string=lambda text: text and "$" in str(text))
        print(f"💰 Elementos con '$': {len(price_elements[:10])} (mostrando 10)")
        for price in price_elements[:5]:
            print(f"   💵 {str(price).strip()}")

        # 7. Estructura general del HTML
        print("\n🏗️ Estructura HTML:")
        main_containers = soup.find_all(
            ["main", "section", "article", "div"],
            class_=lambda x: x
            and any(
                word in x.lower()
                for word in ["container", "main", "content", "catalog"]
            ),
        )
        for container in main_containers[:3]:
            classes = container.get("class", [])
            print(f"   📦 {container.name}: {classes}")

    except Exception as e:
        print(f"❌ Error investigando Jumbo: {e}")


if __name__ == "__main__":
    investigate_jumbo()
