import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'

const API = '/api'

function ChipInput({ label, values, setValues, placeholder }) {
  const [input, setInput] = useState('')

  const add = () => {
    const v = input.trim()
    if (v && !values.includes(v) && values.length < 12) {
      setValues([...values, v])
      setInput('')
    }
  }

  const remove = (i) => setValues(values.filter((_, idx) => idx !== i))

  return (
    <div style={{ marginBottom: 20 }}>
      <label style={{ display: 'block', marginBottom: 6, fontWeight: 600 }}>{label}</label>
      <div style={{ marginBottom: 8 }}>
        {values.map((v, i) => (
          <span key={i} className="chip">
            {v}
            <button type="button" onClick={() => remove(i)}>×</button>
          </span>
        ))}
      </div>
      <input
        value={input}
        onChange={e => setInput(e.target.value)}
        onKeyDown={e => { if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); add() } }}
        placeholder={placeholder}
        style={{ marginBottom: 4 }}
      />
      <small style={{ color: 'var(--text-secondary)' }}>Presiona Enter o coma para agregar. Máx. 12.</small>
    </div>
  )
}

export default function Profile({ token }) {
  const [formacion, setFormacion] = useState([])
  const [experiencia, setExperiencia] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    fetch(`${API}/perfil`, { headers: { Authorization: `Bearer ${token}` } })
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (data) {
          setFormacion(data.formacion ? data.formacion.split(',').map(s => s.trim()).filter(Boolean) : [])
          setExperiencia(data.experiencia ? data.experiencia.split(',').map(s => s.trim()).filter(Boolean) : [])
        }
      })
      .catch(() => {})
  }, [token])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await fetch(`${API}/perfil`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          formacion: formacion.join(', '),
          experiencia: experiencia.join(', '),
        }),
      })
      if (!res.ok) {
        const d = await res.json()
        throw new Error(d.detail || 'Error al guardar')
      }
      navigate('/')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container" style={{ maxWidth: 640 }}>
      <h1 style={{ marginBottom: 8 }}>Tu perfil laboral</h1>
      <p style={{ color: 'var(--text-secondary)', marginBottom: 24 }}>
        Agrega formación y experiencia como etiquetas.
      </p>
      <form onSubmit={handleSubmit}>
        <ChipInput label="Formación" values={formacion} setValues={setFormacion} placeholder="Ej. Contabilidad, Ingeniería de Software" />
        <ChipInput label="Experiencia" values={experiencia} setValues={setExperiencia} placeholder="Ej. SIAF, conciliaciones, reportes" />
        <button type="submit" className="btn-primary" disabled={loading}>
          {loading ? 'Guardando…' : 'Guardar perfil'}
        </button>
        {error && <p className="error">{error}</p>}
      </form>
    </div>
  )
}
