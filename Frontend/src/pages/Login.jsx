import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'

const API = '/api'

export default function Login({ setToken }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const res = await fetch(`${API}/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Error al iniciar sesión')
      setToken(data.access_token)
      navigate('/')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="container" style={{ maxWidth: 420, marginTop: 80 }}>
      <h1 style={{ marginBottom: 8 }}>Emparejamiento Semántico</h1>
      <p style={{ color: 'var(--text-secondary)', marginBottom: 24 }}>Inicia sesión para continuar</p>
      <form onSubmit={handleSubmit}>
        <input type="email" placeholder="Correo electrónico" value={email} onChange={e => setEmail(e.target.value)} required style={{ marginBottom: 12 }} />
        <input type="password" placeholder="Contraseña" value={password} onChange={e => setPassword(e.target.value)} required style={{ marginBottom: 16 }} />
        <button type="submit" className="btn-primary" style={{ width: '100%' }}>Iniciar sesión</button>
        {error && <p className="error">{error}</p>}
      </form>
      <p style={{ marginTop: 16, fontSize: 14 }}>
        ¿No tienes cuenta? <Link to="/register">Regístrate</Link>
      </p>
    </div>
  )
}
