# Roadmap Técnico: JustiCo - Inteligencia Judicial Venezuela ⚖️🤖

JustiCo es una plataforma de análisis legal que utiliza scraping avanzado, procesamiento de lenguaje natural (NLP) y arquitecturas RAG (Retrieval-Augmented Generation) para democratizar el acceso a la jurisprudencia venezolana del TSJ.

## 🚀 Misión del Proyecto
Crear un dataset abierto y una herramienta de consulta semántica para que abogados, estudiantes e investigadores puedan interrogar la jurisprudencia del TSJ mediante lenguaje natural.

---

## 🗺️ Ruta de Desarrollo (Technical Roadmap)

### Fase 1: Extracción de Datos (Scraping & Pipeline)
- [x] **Arquitectura Monorepo**: Base de proyecto React + FastAPI + PostgreSQL.
- [x] **Motor de Descubrimiento**: Script `discovery.py` para listar sentencias por año/sala de `tsj.gob.ve`.
- [x] **Worker de Descarga**: Script `worker.py` para obtener HTML y limpiar texto básico.
- [ ] **Orquestación**: Integrar Redis/Celery para tareas de scraping masivo en segundo plano.
- [ ] **Dashboard de Control**: UI para monitorear el progreso del scraping y la base de datos.

### Fase 2: Motor de Conocimiento (RAG & Vector Storage)
- [ ] **Normalización**: Limpieza profunda de los archivos `.HTML` del TSJ (remoción de menús, headers web, etc.).
- [ ] **Chunking Inteligente**: Dividir sentencias largas por párrafos o secciones legales preservando contexto.
- [ ] **Indexación Vectorial**: Integración con **Qdrant** para búsqueda semántica.
- [ ] **Sincronización SQL-to-Vector**: Proceso que garantice que cada nueva sentencia en PostgreSQL se vectorice automáticamente.

### Fase 3: Interfaz de Inteligencia Judicial (RAG UI)
- [ ] **Búsqueda Semántica**: "Busca sentencias sobre amparo constitucional en temas de propiedad de 2024".
- [ ] **Respuesta Generativa (RAG)**: Integrar LLM (OpenAI o Local Llama-3) para responder preguntas basadas *exclusivamente* en las sentencias encontradas.
- [ ] **Citas dinámicas**: Que la IA indique el número de sentencia y URL de donde obtuvo la respuesta.

### Fase 4: Dataset y Comunidad (Interoperabilidad)
- [ ] **Compatibilidad Hugging Face**: Exportador integrado al backend para subir el dataset refinado a HF.
- [ ] **Formato CSV/Parquet**: Asegurar que las columnas (`status`, `content`, `date`, `chamber`) cumplan estándares de ML.
- [ ] **Documentación API**: Swagger/OpenAPI para que otros investigadores consuman los datos procesados.

---

## 🛠️ Stack Tecnológico
- **Frontend**: React (Vite) + CSS Moderno.
- **Backend**: FastAPI + SQLModel (PostgreSQL).
- **IA/ML**: LangChain + Qdrant + Hugging Face Hub library.
- **Scraping**: HTTPX + BeautifulSoup4.

---

## 📄 Licencia & Ética
Este proyecto tiene fines académicos e informativos. Los datos provienen de fuentes públicas del TSJ Venezuela bajo el principio de transparencia judicial. Se debe respetar los límites de velocidad (rate limiting) del servidor oficial.
