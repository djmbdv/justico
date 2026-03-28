import os
import pandas as pd
from sqlmodel import Session, select
from app.models import Decision, engine
from datasets import Dataset
from huggingface_hub import HfApi

class JustiExporter:
    def __init__(self, repo_id=None):
        self.repo_id = repo_id or os.getenv("HF_REPO_ID", "justico-venezuela-dataset")
        self.token = os.getenv("HF_TOKEN")

    def export_to_hf(self, push=False):
        """Exporta la base de datos de SQL a un Dataset de Hugging Face."""
        with Session(engine) as session:
            statement = select(Decision)
            decisions = session.exec(statement).all()
            
            if not decisions:
                print("No hay datos para exportar.")
                return None

            # Convertir a lista de diccionarios
            data = []
            for d in decisions:
                data.append({
                    "id": d.id,
                    "url": d.url,
                    "expediente": d.expedient_num,
                    "sala": d.chamber,
                    "fecha": d.decision_date.isoformat(),
                    "ponente": d.ponente,
                    "titulo": d.title,
                    "contenido_limpio": d.content_clean,
                    "scraped_at": d.scraped_at.isoformat()
                })

            df = pd.DataFrame(data)
            dataset = Dataset.from_pandas(df)
            
            print(f"Dataset creado localmente con {len(dataset)} registros.")
            
            if push:
                if not self.token:
                    print("Error: No se encontró HF_TOKEN en las variables de entorno.")
                    return dataset
                
                print(f"Subiendo a Hugging Face: {self.repo_id}...")
                dataset.push_to_hub(self.repo_id, token=self.token)
                print("¡Subida completada!")
                
            return dataset

if __name__ == "__main__":
    exporter = JustiExporter()
    exporter.export_to_hf(push=False) # Solo local por defecto
