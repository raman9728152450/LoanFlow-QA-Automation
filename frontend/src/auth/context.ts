import { createContext, useContext } from 'react'
import type { Customer } from '../types/api'

interface AuthContextValue {
  customer: Customer | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (payload: {
    full_name: string
    date_of_birth: string
    phone: string
    address: string
    monthly_income: string
    email: string
    password: string
  }) => Promise<void>
  logout: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
