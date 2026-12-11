import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { authApi, tokenStore } from '../lib/api'
import type { Customer } from '../types/api'
import { AuthContext } from './context'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [customer, setCustomer] = useState<Customer | null>(null)
  const [loading, setLoading] = useState(Boolean(tokenStore.access()))

  useEffect(() => {
    if (!tokenStore.access()) return
    let active = true
    authApi.currentCustomer()
      .then(({ data }) => {
        if (active) setCustomer(data)
      })
      .catch(() => {
        if (active) {
          tokenStore.clear()
          setCustomer(null)
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const { data: tokens } = await authApi.login({ email, password })
    tokenStore.save(tokens)
    try {
      const { data } = await authApi.currentCustomer()
      setCustomer(data)
    } catch (error) {
      tokenStore.clear()
      throw error
    }
  }, [])

  const register = useCallback(async (payload: Parameters<typeof authApi.register>[0]) => {
    await authApi.register(payload)
  }, [])

  const logout = useCallback(async () => {
    const refreshToken = tokenStore.refresh()
    try {
      if (!refreshToken) {
        throw new Error('No refresh token is available to revoke the server session.')
      }
      await authApi.logout({ refresh_token: refreshToken })
    } finally {
      tokenStore.clear()
      setCustomer(null)
    }
  }, [])

  const value = useMemo(() => ({ customer, loading, login, register, logout }), [
    customer, loading, login, register, logout,
  ])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
