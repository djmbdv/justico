from sqlmodel import Session, select
from app.models import Decision, engine
from scraper.tsj_scraper import TSJScraper
import asyncio
from datetime import datetime

class TSJWorker:
    def __init__(self):
        self.scraper = TSJScraper()

    async def process_pending(self, limit: int = 50, notify=None):
        """Busca sentencias sin contenido y procesa su descarga."""
        if notify: await notify(f"📥 Iniciando descarga de {limit} sentencias pendientes...", "info")
        with Session(engine) as session:
            # Buscar sentencias pendientes de descarga
            statement = select(Decision).where(Decision.content_raw == "").limit(limit)
            pending = session.exec(statement).all()
            
            if not pending:
                if notify: await notify("📭 No hay sentencias pendientes de descarga.", "warning")
                return

            print(f"Procesando {len(pending)} sentencias...")
            
            for i, dec in enumerate(pending):
                try:
                    if notify: await notify(f"📄 [{i+1}/{len(pending)}] Descargando: {dec.url[:50]}...", "info")
                    data = await self.scraper.fetch_decision(dec.url)
                    
                    dec.content_raw = "STORED" # Podríamos guardar el HTML real si fuera necesario
                    dec.content_clean = data["content"]
                    dec.title = data["title"]
                    dec.scraped_at = datetime.utcnow()
                    
                    session.add(dec)
                    # Pequeño delay para ser "amigables" con el servidor
                    await asyncio.sleep(1) 
                except Exception as e:
                    print(f"Error procesando {dec.url}: {e}")
            
            session.commit()
            if notify: await notify(f"✅ Lote de {len(pending)} procesado con éxito.", "success")

if __name__ == "__main__":
    from datetime import datetime
    worker = TSJWorker()
    asyncio.run(worker.process_pending())
