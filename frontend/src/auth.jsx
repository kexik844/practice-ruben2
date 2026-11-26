import { createContext, useContext, useEffect, useState } from 'react'
import { api, publicApi, tokens, setSession, clearSession } from './api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(tokens()))
  const [startupError, setStartupError] = useState('')

  async function restore() {
    setLoading(true)
    setStartupError('')
    try {
      setUser(await api('/me/'))
    } catch (error) {
      if (error.status === 401) clearSession()
      else setStartupError(error.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    const ended = () => { setUser(null); setStartupError('') }
    window.addEventListener('session-ended', ended)
    if (tokens()) restore()
    return () => window.removeEventListener('session-ended', ended)
  }, [])

  async function login(username, password) {
    const pair = await publicApi('/token/', { method: 'POST', body: { username, password } })
    setSession(pair)
    try {
      const profile = await api('/me/')
      if (!profile.role) throw new Error('Для пользователя не настроена роль.')
      setUser(profile)
      return profile
    } catch (error) {
      clearSession()
      throw error
    }
  }

  function logout() {
    clearSession()
    setUser(null)
  }

  return <AuthContext.Provider value={{ user, loading, startupError, restore, login, logout }}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}
