import httpx
import asyncio
from datetime import datetime
from sqlmodel import Session, select
from scraper.constants import SALA_MAP
from app.models import Decision, engine
from app.db import get_session

MONTH_MAP = {
    "january": "enero",
    "february": "febrero",
    "march": "marzo",
    "april": "abril",
    "may": "mayo",
    "june": "junio",
    "july": "julio",
    "august": "agosto",
    "september": "septiembre",
    "october": "octubre",
    "november": "noviembre",
    "december": "diciembre"
}

BASE_URL = "https://www.tsj.gob.ve/decisiones"
COMMON_PARAMS = {
    "p_p_id": "displaySentencias_WAR_NoticiasTsjPorlet612",
    "p_p_lifecycle": "2",
    "p_p_state": "normal",
    "p_p_mode": "view",
    "p_p_cacheability": "cacheLevelPage",
    "server[endpoint]": "/services/WSDecision.HTTPEndpoint"
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "X-Requested-With": "XMLHttpRequest"
}

class TSJDiscovery:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0, verify=False, headers=HEADERS)

    async def get_years(self, sala_id: str):
        """Obtiene la lista de años disponibles para una sala."""
        params = {**COMMON_PARAMS, "server[method]": "/listAnoBySala", "SSALAID": sala_id}
        resp = await self.client.get(BASE_URL, params=params)
        return resp.json()

    async def get_days_with_decisions(self, sala_id: str, year: str):
        """Obtiene los días que tienen sentencias para una sala y año específicos."""
        params = {**COMMON_PARAMS, "server[method]": "/listDayByAnoSala", "SALA": sala_id, "ANO": year}
        resp = await self.client.get(BASE_URL, params=params)
        resp.raise_for_status()
        try:
            return resp.json()
        except Exception as e:
            print(f"Error decodificando JSON para Año {year}: {resp.text[:200]}")
            return []

    async def get_decisions_for_day(self, sala_id: str, date_str: str):
        """Obtiene la lista de metadatos de sentencias para un día y sala."""
        params = {**COMMON_PARAMS, "server[method]": "/listDecisionByFechaSala", "FECHA": date_str, "SALA": sala_id}
        resp = await self.client.get(BASE_URL, params=params)
        resp.raise_for_status()
        try:
            return resp.json()
        except Exception as e:
            print(f"Error decodificando JSON para Fecha {date_str}: {resp.text[:200]}")
            return []

    async def discover_range(self, start_year: int, end_year: int, sala_ids=None, notify=None):
        """Recorre un rango de años y salas para encontrar nuevas sentencias."""
        if not sala_ids:
            sala_ids = SALA_MAP.keys()

        if notify: await notify(f"📡 Iniciando descubrimiento: {start_year}-{end_year}", "info")

        for s_id in sala_ids:
            if notify: await notify(f"🏛️ Sala: {sala_name}", "info")
            
            for year in range(start_year, end_year + 1):
                year_str = str(year)
                data = await self.get_days_with_decisions(s_id, year_str)
                days = data.get("coleccion", {}).get("DIA", [])
                if isinstance(days, dict): days = [days]
                if notify: await notify(f"  📅 Año {year_str}: {len(days)} días con actividad", "info")

                for day_data in days:
                    fecha = day_data.get("FECHA")
                    if not fecha: continue
                    
                    data_dec = await self.get_decisions_for_day(s_id, fecha)
                    decisions = data_dec.get("coleccion", {}).get("SENTENCIA", [])
                    if isinstance(decisions, dict): decisions = [decisions]
                    print(f"    Fecha {fecha}: Encontradas {len(decisions)} sentencias.")
                    await self._save_decisions(decisions, s_id, fecha, notify=notify)

    async def _save_decisions(self, decisions_list, sala_id, date_str, notify=None):
        """Guarda los metadatos descubiertos en la base de datos."""
        new_count = 0
        with Session(engine) as session:
            for d in decisions_list:
                # Las llaves correctas según el diagnóstico AJAX son prefijadas con 'SSENT' o 'SPON'
                id_sent = d.get("SSENTID")
                if not id_sent:
                    print(f"      Saltando item sin ID: {d}")
                    continue

                # Construir URL historica
                doc_path = d.get("SSENTNOMBREDOC_ANT")
                if isinstance(doc_path, str):
                    # El doc_path suele venir como "scon/february/..." y necesitamos "scon/febrero/..."
                    parts = doc_path.split("/")
                    if len(parts) > 1:
                        month_eng = parts[1].lower()
                        if month_eng in MONTH_MAP:
                            parts[1] = MONTH_MAP[month_eng]
                            doc_path = "/".join(parts)
                    url = f"https://historico.tsj.gob.ve/decisiones/{doc_path}"
                else:
                    sala_dir = SALA_MAP[sala_id]["dir"]
                    url = f"https://historico.tsj.gob.ve/decisiones/{sala_dir}/{id_sent}.HTML"

                # Evitar duplicados
                existing = session.exec(select(Decision).where(Decision.url == url)).first()
                if existing: 
                    # print(f"      Ya existe: {url}")
                    continue

                print(f"      Guardando nueva: {url}")
                
                # Manejar títulos nulos
                titulo = d.get("SSENTTITULO")
                if isinstance(titulo, dict) and "@nil" in titulo:
                    titulo = f"Sentencia {d.get('SSENTNUMERO')} - Exp {d.get('SSENTEXPEDIENTE')}"

                new_dec = Decision(
                    url=url,
                    expedient_num=d.get("SSENTEXPEDIENTE", "N/A"),
                    sentence_num=d.get("SSENTNUMERO"),
                    chamber=SALA_MAP[sala_id]["name"],
                    decision_date=datetime.strptime(date_str, "%d/%m/%Y").date(),
                    ponente=d.get("SPONENOMBRE"),
                    title=titulo,
                    summary=d.get("SSENTDECISION"),
                    content_raw="",
                    content_clean=""
                )
                session.add(new_dec)
                new_count += 1
            session.commit()
            if new_count > 0 and notify:
                await notify(f"    ✅ Guardadas {new_count} nuevas sentencias del {date_str}", "success")

if __name__ == "__main__":
    import sys
    discovery = TSJDiscovery()
    
    start = 2024
    end = 2024
    salas = ["005"] # Constitucional por defecto
    
    if len(sys.argv) >= 2:
        start = int(sys.argv[1])
        end = int(sys.argv[2])
    if len(sys.argv) >= 4:
        salas = sys.argv[3:]
        
    asyncio.run(discovery.discover_range(start, end, salas))
