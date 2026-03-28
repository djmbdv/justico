from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select
from typing import List
from .models import Decision, engine
from .db import get_session
from scraper.discovery import TSJDiscovery
from scraper.worker import TSJWorker
from processing.processor import JustiProcessor
from fastapi import BackgroundTasks, WebSocket, WebSocketDisconnect
import uvicorn
import json
import asyncio

app = FastAPI(title="JustiCo API", version="0.1.0")

# Administrador de WebSockets
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str, level: str = "info"):
        data = json.dumps({"message": message, "level": level, "time": asyncio.get_event_loop().time()})
        for connection in self.active_connections:
            try:
                await connection.send_text(data)
            except Exception:
                pass

manager = ConnectionManager()

@app.get("/decisions", response_model=List[Decision])
async def list_decisions(session: Session = Depends(get_session)):
    """Lista las sentencias disponibles en la base de datos."""
    return session.exec(select(Decision).order_by(Decision.decision_date.desc())).all()

@app.get("/decisions/{decision_id}", response_model=Decision)
async def get_decision(decision_id: int, session: Session = Depends(get_session)):
    """Obtiene el detalle de una sentencia específica."""
    decision = session.get(Decision, decision_id)
    if not decision:
        raise HTTPException(status_code=404, detail="Sentencia no encontrada")
    return decision

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text() # Esperar a que el cliente mantenga activa la conexión
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.post("/scrape/discover")
async def start_discovery(background_tasks: BackgroundTasks, year: int = 2024, sala: str = "005"):
    """Inicia el escaneo de nuevas sentencias en segundo plano."""
    discovery = TSJDiscovery()
    background_tasks.add_task(discovery.discover_range, year, year, [sala], notify=manager.broadcast)
    return {"message": f"Descubrimiento iniciado para Año {year}, Sala {sala}"}

@app.post("/scrape/process")
async def start_processing(background_tasks: BackgroundTasks):
    """Inicia la descarga de contenidos de las sentencias pendientes."""
    worker = TSJWorker()
    background_tasks.add_task(worker.process_pending, notify=manager.broadcast)
    return {"message": "Procesamiento de contenidos iniciado"}

@app.post("/scrape/index")
async def start_indexing(background_tasks: BackgroundTasks):
    """Inicia la vectorización de las sentencias descargadas."""
    processor = JustiProcessor()
    background_tasks.add_task(processor.index_pending, notify=manager.broadcast)
    return {"message": "Indexación vectorial iniciada"}

@app.post("/api/v1/ask")
async def ask_legal_assistant(query: str, chamber: str = None):
    """Consulta RAG sobre la jurisprudencia usando búsqueda semántica."""
    processor = JustiProcessor()
    
    # 1. Búsqueda semántica en Qdrant
    search_results = processor.search(query, limit=3, chamber=chamber)
    
    if not search_results:
        return {
            "answer": "No encontré jurisprudencia relevante para tu consulta.",
            "sources": []
        }

    # 2. Construir contexto
    context_parts = []
    sources = []
    seen_ids = set()
    
    for hit in search_results:
        context_parts.append(f"Sentencia: {hit.payload['title']}\nTexto: {hit.payload['text']}")
        if hit.payload['decision_id'] not in seen_ids:
            sources.append({
                "id": hit.payload['decision_id'],
                "title": hit.payload['title'],
                "url": hit.payload['url']
            })
            seen_ids.add(hit.payload['decision_id'])
    
    context_text = "\n---\n".join(context_parts)
    
    # 3. (OPCIONAL) Generación con LLM
    # Por ahora simulamos la respuesta basada en el contexto encontrado 
    # ya que no tenemos una API Key de OpenAI configurada por defecto.
    answer = f"Basado en {len(sources)} sentencias del TSJ, encontré información relevante:\n\n"
    answer += context_parts[0][:500] + "..." # Resumen simple
    
    return {
        "answer": answer,
        "sources": sources,
        "context_debug": context_text[:1000] # Para propósitos de desarrollo
    }

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
