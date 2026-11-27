import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

const API = '/api'

export default function Dashboard({ token, logout }) {
  const [perfil, setPerfil] = useState(null)

  useEffect(() => {
    fetch(`${API}/perfil`, { headers: { Authorization: `Bearer ${token}` } })
      .then(r => r.ok ? r.json() : null)
      .then(setPerfil)
      .catch(() => {})
  }, [token])

  return (
    <div className="container">
      <div className="header">
        <h1>Emparejamiento Semántico</h1>
        <div style={{ display: 'flex', gap: 12 }}>
          <Link to="/acerca" className="btn-secondary">Acerca de</Link>
          <button onClick={logout} className="btn-secondary">Cerrar sesión</button>
        </div>
      </div>

      <h2 style={{ marginBottom: 8 }}>Hola</h2>
      <p style={{ color: 'var(--text-secondary)', marginBottom: 28 }}>
        {perfil ? 'Tu perfil está listo.' : 'Completa tu perfil para buscar ofertas.'}
      </p>

      <div style={{ display: 'flex', gap: 12, marginBottom: 32, flexWrap: 'wrap' }}>
        <Link to="/ranking" className="btn-primary">Buscar ofertas</Link>
        <Link to="/perfil" className="btn-secondary">Editar perfil</Link>
        <Link to="/resultados" className="btn-secondary">Mis resultados</Link>
      </div>

      {perfil && (
        <div className="card">
          <h3 style={{ marginBottom: 12 }}>Texto que se envía al modelo</h3>
          <p style={{ color: 'var(--text-secondary)', fontSize: 14, marginBottom: 8 }}>
            Así se arma tu perfil antes de calcular la afinidad:
          </p>
          <div style={{ background: '#1B1F23', padding: 14, borderRadius: 8, fontFamily: 'monospace', fontSize: 14, lineHeight: 1.5, border: '1px solid var(--border)' }}>
            {perfil.texto_canonico || `Formacion: ${perfil.formacion}. Experiencia: ${perfil.experiencia}`}
          </div>
        </div>
      )}
    </div>
  )
}
