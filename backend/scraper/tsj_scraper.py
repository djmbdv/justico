import httpx
from bs4 import BeautifulSoup
import re

class TSJScraper:
    def __init__(self):
        self.base_url = "https://historico.tsj.gob.ve/decisiones"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    async def fetch_decision(self, url: str):
        """Descarga y limpia una sentencia del TSJ."""
        async with httpx.AsyncClient(headers=self.headers, follow_redirects=True, verify=False) as client:
            response = await client.get(url)
            response.raise_for_status()
            return self.parse_decision(response.text)

    def parse_decision(self, html_content: str):
        """Extrae el contenido de texto limpio de la sentencia."""
        soup = BeautifulSoup(html_content, "lxml")
        
        # El contenido principal suele estar en el body, 
        # pero eliminamos scripts, estilos y menús laterales si existen.
        for tag in soup(["script", "style", "nav", "header", "footer"]):
            tag.decompose()

        # Extraer texto y limpiar espacios
        text = soup.get_text(separator="\n")
        clean_text = re.sub(r'\n+', '\n', text).strip()
        
        return {
            "title": soup.title.string if soup.title else "Sin Título",
            "content": clean_text
        }

# Ejemplo de uso
if __name__ == "__main__":
    import asyncio
    scraper = TSJScraper()
    # URL de ejemplo encontrada en la investigación
    example_url = "https://historico.tsj.gob.ve/decisiones/scon/marzo/354509-0406-27326-2026-26-0462.HTML"
    
    async def run():
        try:
            data = await scraper.fetch_decision(example_url)
            print(f"Título: {data['title']}")
            print(f"Contenido (primeros 500 caracteres):\n{data['content'][:500]}...")
        except Exception as e:
            print(f"Error: {e}")

    asyncio.run(run())
