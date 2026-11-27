import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'

const API = '/api'

export default function Register({ setToken }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [nombre, setNombre] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const res = await fetch(`${API}/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, nombre }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Error al registrarse')
      setToken(data.access_token)
      navigate('/')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="container" style={{ maxWidth: 420, marginTop: 80 }}>
      <h1 style={{ marginBottom: 8 }}>Crear cuenta</h1>
      <p style={{ color: 'var(--text-secondary)', marginBottom: 24 }}>Regístrate para empezar</p>
      <form onSubmit={handleSubmit}>
        <input type="text" placeholder="Nombre" value={nombre} onChange={e => setNombre(e.target.value)} style={{ marginBottom: 12 }} />
        <input type="email" placeholder="Correo electrónico" value={email} onChange={e => setEmail(e.target.value)} required style={{ marginBottom: 12 }} />
        <input type="password" placeholder="Contraseña" value={password} onChange={e => setPassword(e.target.value)} required style={{ marginBottom: 16 }} />
        <button type="submit" className="btn-primary" style={{ width: '100%' }}>Registrarse</button>
        {error && <p className="error">{error}</p>}
      </form>
      <p style={{ marginTop: 16, fontSize: 14 }}>
        ¿Ya tienes cuenta? <Link to="/login">Inicia sesión</Link>
      </p>
    </div>
  )
}
