import { Link } from 'react-router-dom'

export default function About() {
  return (
    <div className="container" style={{ maxWidth: 640 }}>
      <div className="header">
        <h1>Acerca de esta herramienta</h1>
        <Link to="/" className="btn-secondary">Volver</Link>
      </div>
      <div className="card" style={{ marginBottom: 16 }}>
        <h3 style={{ marginBottom: 8 }}>¿Qué hace?</h3>
        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.5 }}>
          Compara tu formación y experiencia con las ofertas de empleo del MTPE usando un modelo de inteligencia artificial que entiende el significado de los textos, no solo las palabras exactas.
        </p>
      </div>
      <div className="card" style={{ marginBottom: 16 }}>
        <h3 style={{ marginBottom: 8 }}>¿Qué es ESCO?</h3>
        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.5 }}>
          ESCO es un sistema europeo de clasificación de ocupaciones y competencias. En los resultados lo usamos para mostrarte el tipo de puesto al que corresponde cada oferta de forma estandarizada.
        </p>
      </div>
      <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
        Esta aplicación corre en tu computadora (modo local) y no envía tus datos a internet.
      </p>
    </div>
  )
}
