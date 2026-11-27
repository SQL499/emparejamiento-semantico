import { Routes, Route, Navigate } from 'react-router-dom'
import { useState, useEffect } from 'react'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import Profile from './pages/Profile'
import Ranking from './pages/Ranking'
import Results from './pages/Results'
import About from './pages/About'
import OfertaDetail from './pages/OfertaDetail'

export default function App() {
  const [token, setToken] = useState(localStorage.getItem('token') || null)

  useEffect(() => {
    if (token) localStorage.setItem('token', token)
    else localStorage.removeItem('token')
  }, [token])

  const logout = () => setToken(null)

  return (
    <Routes>
      <Route path="/login" element={<Login setToken={setToken} />} />
      <Route path="/register" element={<Register setToken={setToken} />} />
      <Route path="/" element={token ? <Dashboard token={token} logout={logout} /> : <Navigate to="/login" />} />
      <Route path="/perfil" element={token ? <Profile token={token} /> : <Navigate to="/login" />} />
      <Route path="/ranking" element={token ? <Ranking token={token} /> : <Navigate to="/login" />} />
      <Route path="/resultados" element={token ? <Results token={token} /> : <Navigate to="/login" />} />
      <Route path="/oferta/:avisoid" element={token ? <OfertaDetail /> : <Navigate to="/login" />} />
      <Route path="/acerca" element={<About />} />
    </Routes>
  )
}
