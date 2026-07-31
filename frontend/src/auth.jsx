import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import api from './api/client'

const AuthContext = createContext(null)
const STORAGE = {
  token: 'cn_token',
  role: 'cn_role',
  email: 'cn_email',
  name: 'cn_name',
}

function readStored() {
  return {
    token: localStorage.getItem(STORAGE.token),
    role: localStorage.getItem(STORAGE.role),
    email: localStorage.getItem(STORAGE.email),
    name: localStorage.getItem(STORAGE.name),
  }
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(readStored)

  const applySession = useCallback((data) => {
    localStorage.setItem(STORAGE.token, data.access_token)
    localStorage.setItem(STORAGE.role, data.role)
    localStorage.setItem(STORAGE.email, data.email)
    localStorage.setItem(STORAGE.name, data.name || '')
    setSession({
      token: data.access_token,
      role: data.role,
      email: data.email,
      name: data.name || '',
    })
  }, [])

  const loginAdmin = useCallback(
    async (email, password) => {
      const { data } = await api.post('/auth/admin/login', { email, password })
      applySession(data)
      return data
    },
    [applySession],
  )

  const loginAttendee = useCallback(
    async (email) => {
      const { data } = await api.post('/auth/attendee/login', { email })
      applySession(data)
      return data
    },
    [applySession],
  )

  const logout = useCallback(async () => {
    try {
      await api.post('/auth/logout')
    } catch {
      /* client-side logout still proceeds */
    }
    Object.values(STORAGE).forEach((k) => localStorage.removeItem(k))
    setSession({ token: null, role: null, email: null, name: null })
  }, [])

  const value = useMemo(
    () => ({
      ...session,
      isAuthenticated: Boolean(session.token),
      isAdmin: session.role === 'admin',
      isAttendee: session.role === 'attendee',
      loginAdmin,
      loginAttendee,
      logout,
    }),
    [session, loginAdmin, loginAttendee, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
