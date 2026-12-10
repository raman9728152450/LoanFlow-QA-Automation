import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/context'

export function ProtectedRoute() {
  const { customer, loading } = useAuth()
  const location = useLocation()
  if (loading) {
    return (
      <div className="page-loading" data-testid="auth-loading">
        <span className="spinner" />
        <span>Checking your secure session…</span>
      </div>
    )
  }
  return customer ? <Outlet /> : <Navigate to="/login" replace state={{ from: location.pathname }} />
}
