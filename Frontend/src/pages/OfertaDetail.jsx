import { useLocation, Link } from 'react-router-dom'

const BACK_ROUTES = ['/resultados', '/ranking']

export default function OfertaDetail() {
  const { state } = useLocation()
  const oferta = state?.oferta
  const backTo = BACK_ROUTES.includes(state?.from) ? state.from : '/ranking'

  if (!oferta) {
    return (
      <div className="container">
        <p>No se encontró la oferta.</p>
        <Link to={backTo} className="btn-secondary">Volver</Link>
      </div>
    )
  }

  return (
    <div className="container" style={{ maxWidth: 720 }}>
      <div className="header">
        <h1>Detalle de oferta</h1>
        <Link to={backTo} className="btn-secondary">Volver</Link>
      </div>

      <div className="card">
        <div style={{ color: 'var(--accent)', fontWeight: 600, marginBottom: 8 }}>
          Score: {oferta.score} {oferta.rank ? `· Puesto #${oferta.rank}` : ''}
        </div>
        <h2 style={{ marginBottom: 8 }}>{oferta.titulo || 'Sin título'}</h2>
        <p style={{ color: 'var(--text-secondary)', marginBottom: 16 }}>
          {oferta.sector || 'Sector no especificado'}
        </p>

        <h3 style={{ fontSize: 15, marginBottom: 6 }}>Tipo de puesto</h3>
        <p style={{ color: 'var(--text-secondary)', marginBottom: 16 }}>
          {oferta.ocupacion || 'No especificado'}
        </p>

        <h3 style={{ fontSize: 15, marginBottom: 6 }}>Identificador</h3>
        <p style={{ color: 'var(--text-secondary)' }}>AVISOID: {oferta.avisoid}</p>
      </div>
    </div>
  )
}
