import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

const API = '/api'

export default function Results({ token }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    fetch(`${API}/resultados`, { headers: { Authorization: `Bearer ${token}` } })
      .then(async r => {
        if (!r.ok) {
          const d = await r.json()
          throw new Error(d.detail || 'Sin resultados')
        }
        return r.json()
      })
      .then(setData)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [token])

  if (loading) return <div className="container"><p>Cargando…</p></div>
  if (error) return <div className="container"><p className="error">{error}</p><Link to="/ranking" className="btn-secondary">Buscar ofertas</Link></div>
  if (!data) return null

  return (
    <div className="container">
      <div className="header">
        <h1>Mis resultados guardados</h1>
        <Link to="/" className="btn-secondary">Volver</Link>
      </div>
      <p style={{ color: 'var(--text-secondary)', marginBottom: 16 }}>Último ranking calculado</p>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        {data.resultados.map(r => (
          <div
            key={r.avisoid}
            className="card"
            style={{ cursor: 'pointer' }}
            onClick={() => navigate(`/oferta/${r.avisoid}`, { state: { oferta: r, from: '/resultados' } })}
          >
            <div style={{ color: 'var(--accent)', fontWeight: 600 }}>#{r.rank} · {r.score}</div>
            <div style={{ fontWeight: 600, marginTop: 4 }}>{r.titulo || 'Sin título'}</div>
            <div style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
              {r.sector || '—'} · {r.ocupacion || 'Tipo de puesto no especificado'}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}