import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

const API = '/api'

export default function Ranking({ token }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    fetch(`${API}/match`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({}),
    })
      .then(async r => {
        if (!r.ok) {
          const d = await r.json()
          throw new Error(d.detail || 'Error al buscar')
        }
        return r.json()
      })
      .then(setData)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [token])

  if (loading) return <div className="container"><p>Calculando ranking…</p></div>
  if (error) return <div className="container"><p className="error">{error}</p><Link to="/perfil" className="btn-secondary">Completar perfil</Link></div>
  if (!data) return null

  return (
    <div className="container">
      <div className="header">
        <h1>Ofertas recomendadas</h1>
        <Link to="/" className="btn-secondary">Volver</Link>
      </div>
      <p style={{ color: 'var(--text-secondary)', marginBottom: 8 }}>
        Tiempo: {data.tiempo_ms} ms
      </p>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        {data.resultados.map(r => (
          <div
            key={r.avisoid}
            className="card"
            style={{ cursor: 'pointer' }}
            onClick={() => navigate(`/oferta/${r.avisoid}`, { state: { oferta: r, from: '/ranking' } })}
          >
            <div style={{ color: 'var(--accent)', fontWeight: 600, marginBottom: 4 }}>#{r.rank} · {r.score}</div>
            <div style={{ fontWeight: 600 }}>{r.titulo || 'Sin título'}</div>
            <div style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
              {r.sector || '—'} · {r.ocupacion || 'Tipo de puesto no especificado'}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}