import os
from sqlmodel import Session, select
from app.models import Decision, engine
from qdrant_client import QdrantClient
from qdrant_client.http import models
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from datetime import datetime

# Configuración
QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", 6333))
COLLECTION_NAME = "tsj_decisions"

class JustiProcessor:
    def __init__(self):
        self.client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
        # Usamos un modelo ligero y efectivo para español
        self.embeddings = HuggingFaceEmbeddings(model_name="hiiamsid/sentence_similarity_spanish_es")
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100,
            separators=["\n\n", "\n", ".", " ", ""]
        )
        self._ensure_collection()

    def _ensure_collection(self):
        """Asegura que la colección existe en Qdrant."""
        collections = self.client.get_collections().collections
        exists = any(c.name == COLLECTION_NAME for c in collections)
        
        if not exists:
            print(f"Creando colección {COLLECTION_NAME} en Qdrant...")
            self.client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=models.VectorParams(
                    size=768, # Dimensión para el modelo hiiiamsid/...
                    distance=models.Distance.COSINE
                )
            )

    async def index_pending(self, limit=20, notify=None):
        """Busca sentencias con contenido no vectorizadas y las sube a Qdrant."""
        if notify: await notify(f"🧠 Iniciando indexación de {limit} sentencias...", "info")
        with Session(engine) as session:
            statement = select(Decision).where(
                Decision.content_clean != "", 
                Decision.vectorized == False
            ).limit(limit)
            pending = session.exec(statement).all()

            if not pending:
                if notify: await notify("📭 No hay sentencias pendientes de vectorización.", "warning")
                return 0

            print(f"Vectorizando {len(pending)} sentencias...")
            
            for i, dec in enumerate(pending):
                try:
                    if notify: await notify(f"🔮 [{i+1}/{len(pending)}] Vectorizando: {dec.title[:40]}...", "info")
                    # Crear chunks
                    chunks = self.text_splitter.split_text(dec.content_clean)
                    
                    # Preparar puntos para Qdrant
                    points = []
                    for i, chunk in enumerate(chunks):
                        # Generar ID único para el chunk
                        point_id = f"dec_{dec.id}_chunk_{i}"
                        
                        # Generar vector
                        vector = self.embeddings.embed_query(chunk)
                        
                        # Payload con metadatos para filtrado legal
                        payload = {
                            "decision_id": dec.id,
                            "chunk_index": i,
                            "text": chunk,
                            "chamber": dec.chamber,
                            "date": dec.decision_date.isoformat(),
                            "url": dec.url,
                            "title": dec.title
                        }
                        
                        points.append(models.PointStruct(
                            id=point_id,
                            vector=vector,
                            payload=payload
                        ))

                    # Upsert masivo para esta sentencia
                    if points:
                        self.client.upsert(
                            collection_name=COLLECTION_NAME,
                            points=points
                        )
                    
                    # Marcar como vectorizada
                    dec.vectorized = True
                    session.add(dec)
                    print(f"  Sentencia {dec.id} indexada ({len(chunks)} chunks).")
                    
                except Exception as e:
                    print(f"Error indexando sentencia {dec.id}: {e}")
            
            session.commit()
            if notify: await notify(f"✅ Sincronización con Qdrant completada para {len(pending)} docs.", "success")
            return len(pending)

    def search(self, query: str, limit=5, chamber=None):
        """Búsqueda semántica en Qdrant."""
        vector = self.embeddings.embed_query(query)
        
        filter_query = None
        if chamber:
            filter_query = models.Filter(
                must=[models.FieldCondition(key="chamber", match=models.MatchValue(value=chamber))]
            )

        results = self.client.search(
            collection_name=COLLECTION_NAME,
            query_vector=vector,
            limit=limit,
            query_filter=filter_query
        )
        
        return results

if __name__ == "__main__":
    import asyncio
    proc = JustiProcessor()
    asyncio.run(proc.index_pending())
