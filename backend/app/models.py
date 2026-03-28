from datetime import date, datetime
from typing import Optional
from sqlmodel import Field, SQLModel, create_engine, Session

class Decision(SQLModel, table=True):
    """Modelo de base de datos para almacenar una sentencia del TSJ."""
    id: Optional[int] = Field(default=None, primary_key=True)
    
    # Identificadores TSJ
    url: str = Field(unique=True, index=True)
    expedient_num: str = Field(index=True)
    sentence_num: Optional[str] = Field(default=None, index=True)
    
    # Metadatos del caso
    chamber: str = Field(index=True) # Sala
    decision_date: date = Field(index=True)
    ponente: Optional[str] = Field(default=None, index=True)
    procedure: Optional[str] = Field(default=None) # Procedimiento
    parties: Optional[str] = Field(default=None) # Partes del juicio
    
    # Contenido de la sentencia
    title: Optional[str] = Field(default=None)
    summary: Optional[str] = Field(default=None)
    content_raw: str # HTML original o texto bruto
    content_clean: str # Texto normalizado para LLM/Hugging Face
    
    # Seguimiento técnico
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    vectorized: bool = Field(default=False)
    hf_uploaded: bool = Field(default=False)

# Configuración de la base de datos (PostgreSQL vía Docker Compose puerto 5444)
DATABASE_URL = "postgresql://user:password@localhost:5444/justico"
engine = create_engine(DATABASE_URL)

def init_db():
    SQLModel.metadata.create_all(engine)

if __name__ == "__main__":
    init_db()
    print("Base de Datos Inicializada correctamente.")
