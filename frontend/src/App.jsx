import { useState, useEffect } from 'react'
import './App.css'

function App() {
  const [decisions, setDecisions] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)
  const [query, setQuery] = useState('')
  const [chat, setChat] = useState([])
  const [isTyping, setIsTyping] = useState(false)
  const [scraperStatus, setScraperStatus] = useState('')
  const [logs, setLogs] = useState([])

  useEffect(() => {
    fetchDecisions()
    
    // WebSocket para monitoreo en vivo
    const ws = new WebSocket('ws://localhost:8000/ws')
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      setLogs(prev => [data, ...prev].slice(0, 50)) // Mantener últimos 50 logs
    }
    return () => ws.close()
  }, [])

  const fetchDecisions = async () => {
    try {
      const response = await fetch('http://localhost:8000/decisions')
      const data = await response.json()
      setDecisions(data)
    } catch (error) {
      console.error("Error fetching decisions:", error)
    } finally {
      setLoading(false)
    }
  }

  const handleDiscovery = async () => {
    setScraperStatus('Iniciando búsqueda...')
    try {
      await fetch('http://localhost:8000/scrape/discover', { method: 'POST' })
      setScraperStatus('Búsqueda en segundo plano...')
    } catch (e) { setScraperStatus('Error al iniciar') }
  }

  const handleProcess = async () => {
    setScraperStatus('Iniciando descarga...')
    try {
      await fetch('http://localhost:8000/scrape/process', { method: 'POST' })
      setScraperStatus('Descargando contenidos...')
    } catch (e) { setScraperStatus('Error al iniciar') }
  }

  const handleIndex = async () => {
    setScraperStatus('Vectorizando...')
    try {
      await fetch('http://localhost:8000/scrape/index', { method: 'POST' })
      setScraperStatus('Sincronizando Qdrant...')
    } catch (e) { setScraperStatus('Error al iniciar') }
  }

  const handleAsk = async (e) => {
    e.preventDefault()
    if (!query) return
    const newMsg = { type: 'user', text: query }
    setChat([...chat, newMsg])
    setQuery('')
    setIsTyping(true)

    try {
      const res = await fetch(`http://localhost:8000/api/v1/ask?query=${encodeURIComponent(query)}`, { method: 'POST' })
      const data = await res.json()
      setChat(prev => [...prev, { type: 'ai', text: data.answer, sources: data.sources }])
    } catch (e) {
      setChat(prev => [...prev, { type: 'ai', text: 'Error al consultar el modelo.' }])
    } finally {
      setIsTyping(false)
    }
  }

  return (
    <div className="justico-app">
      <header className="glass-nav">
        <div className="logo">
          <span className="icon">⚖️</span>
          <h1>JustiCo</h1>
        </div>
        <div className="nav-info">
          <span className="badge">TSJ Venezuela</span>
        </div>
      </header>

      <main className="container">
        <aside className="sidebar">
          <div className="admin-panel">
            <h3>Admin Scraper</h3>
            <div className="status-badge">{scraperStatus || 'IDLE'}</div>
            <button className="btn-admin" onClick={handleDiscovery}>🔍 Buscar Nuevas</button>
            <button className="btn-admin" onClick={handleProcess}>📥 Descargar Contenido</button>
            <button className="btn-admin btn-vector" onClick={handleIndex}>🧠 Indexar RAG (Qdrant)</button>
          </div>

          <div className="live-monitor">
            <h3>Monitoreo en Vivo</h3>
            <div className="terminal">
              {logs.length === 0 && <span className="term-dim">Esperando eventos...</span>}
              {logs.map((log, i) => (
                <div key={i} className={`log-entry ${log.level}`}>
                  <span className="time">[{new Date().toLocaleTimeString()}]</span> {log.message}
                </div>
              ))}
            </div>
          </div>

          <div className="filter-panel">
            <h3>Filtros de Base</h3>
            <div className="filter-group">
              <label>Sala</label>
              <select>
                <option>Constitucional</option>
                <option>Electoral</option>
                <option>Civil</option>
              </select>
            </div>
            <button className="btn-sync" onClick={fetchDecisions}>🔄 Refrescar Lista</button>
          </div>
        </aside>

        <section className="content-area">
          <div className="chat-section">
            <h2>Asistente Judicial AI</h2>
            <div className="chat-window">
              {chat.length === 0 && <p className="chat-empty">Haz una pregunta legal basada en la jurisprudencia del TSJ...</p>}
              {chat.map((msg, i) => (
                <div key={i} className={`chat-bubble ${msg.type}`}>
                  {msg.text}
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="sources">
                      <p>Fuentes:</p>
                      {msg.sources.map(s => (
                        <a key={s.id} href={s.url} target="_blank" rel="noreferrer" className="source-link">
                           [{s.title.substring(0, 20)}...]
                        </a>
                      ))}
                    </div>
                  )}
                </div>
              ))}
              {isTyping && <div className="chat-bubble ai typing">Analizando jurisprudencia...</div>}
            </div>
            <form className="chat-input" onSubmit={handleAsk}>
              <input 
                type="text" 
                placeholder="Ej: ¿Cuáles son los requisitos de un amparo?" 
                value={query}
                onChange={e => setQuery(e.target.value)}
              />
              <button type="submit">Preguntar</button>
            </form>
          </div>

          <div className="section-divider">
            <h3>Sentencias Indexadas</h3>
          </div>
          {loading ? (
            <div className="loader">Buscando sentencias...</div>
          ) : decisions.length === 0 ? (
            <div className="empty">No hay sentencias descargadas aún.</div>
          ) : (
            <div className="decision-grid">
              {decisions.map(d => (
                <div key={d.id} className="decision-card" onClick={() => setSelected(d)}>
                  <div className="card-header">
                    <span className="chamber-tag">{d.chamber}</span>
                    <span className="date">{d.decision_date}</span>
                  </div>
                  <h3>Expediente: {d.expedient_num}</h3>
                  <p className="ponente">Ponente: {d.ponente || 'N/A'}</p>
                  <p className="summary">{d.title}</p>
                  <div className="card-footer">
                    <span>Sentencia: {d.sentence_num}</span>
                    <button className="btn-view">Ver Detalle</button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>

      {selected && (
        <div className="modal-overlay" onClick={() => setSelected(null)}>
          <div className="modal-content glass" onClick={e => e.stopPropagation()}>
            <header>
              <h2>Detalle de la Sentencia</h2>
              <button className="close" onClick={() => setSelected(null)}>×</button>
            </header>
            <div className="modal-body">
              <div className="meta-box">
                <p><strong>Sala:</strong> {selected.chamber}</p>
                <p><strong>Fecha:</strong> {selected.decision_date}</p>
                <p><strong>Expediente:</strong> {selected.expedient_num}</p>
                <p><strong>Ponente:</strong> {selected.ponente}</p>
              </div>
              <h3>Contenido:</h3>
              <div className="content-text">
                {selected.content_clean || "Cargando contenido completo..."}
              </div>
              <a href={selected.url} target="_blank" rel="noreferrer" className="external-link">Ver en historico.tsj.gob.ve</a>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App
