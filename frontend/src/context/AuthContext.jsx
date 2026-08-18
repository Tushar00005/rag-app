import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { loginUser, registerUser, logoutUser } from '../services/authService'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const stored = localStorage.getItem('rag_user')
    return stored ? JSON.parse(stored) : null
  })
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (user) {
      localStorage.setItem('rag_user', JSON.stringify(user))
    } else {
      localStorage.removeItem('rag_user')
    }
  }, [user])

  const login = useCallback(async (email, password) => {
    setLoading(true)
    try {
      const data = await loginUser({ email, password })
      localStorage.setItem('rag_access_token', data.access_token)
      setUser(data.user)
      return data.user
    } finally {
      setLoading(false)
    }
  }, [])

  const register = useCallback(async (name, email, password, confirmPassword) => {
    setLoading(true)
    try {
      const data = await registerUser({ name, email, password, confirmPassword })
      localStorage.setItem('rag_access_token', data.access_token)
      setUser(data.user)
      return data.user
    } finally {
      setLoading(false)
    }
  }, [])

  const logout = useCallback(async () => {
    await logoutUser()
    localStorage.removeItem('rag_access_token')
    localStorage.removeItem('rag_user')
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, isAuthenticated: !!user }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within an AuthProvider')
  return ctx
}
