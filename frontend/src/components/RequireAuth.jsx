import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../auth'

export default function RequireAuth({ role, children }) {
  const { isAuthenticated, role: currentRole } = useAuth()
  const location = useLocation()

  if (!isAuthenticated) {
    const to = role === 'admin' ? '/admin/login' : '/login'
    return <Navigate to={to} replace state={{ from: location }} />
  }

  if (role && currentRole !== role) {
    return <Navigate to="/" replace />
  }

  return children
}
