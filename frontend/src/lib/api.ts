import axios, {
  type AxiosError,
  type AxiosRequestConfig,
  type InternalAxiosRequestConfig,
} from 'axios'
import type {
  Customer,
  CustomerProfile,
  CustomerProfileUpdate,
  EligibilityResponse,
  KycResponse,
  Loan,
  LoanRequest,
  LoginRequest,
  RegistrationRequest,
  Repayment,
  TokenResponse,
} from '../types/api'

declare module 'axios' {
  interface AxiosRequestConfig {
    skipAuthRefresh?: boolean
    _retry?: boolean
  }
  interface InternalAxiosRequestConfig {
    skipAuthRefresh?: boolean
    _retry?: boolean
  }
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'
const accessTokenKey = 'loanflow.accessToken'
const refreshTokenKey = 'loanflow.refreshToken'

export const tokenStore = {
  access: () => sessionStorage.getItem(accessTokenKey),
  refresh: () => sessionStorage.getItem(refreshTokenKey),
  save: (tokens: TokenResponse) => {
    sessionStorage.setItem(accessTokenKey, tokens.access_token)
    sessionStorage.setItem(refreshTokenKey, tokens.refresh_token)
  },
  clear: () => {
    sessionStorage.removeItem(accessTokenKey)
    sessionStorage.removeItem(refreshTokenKey)
  },
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 15_000,
})

export const refreshClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 15_000,
})

let refreshInFlight: Promise<string> | null = null

function expireSession() {
  tokenStore.clear()
  if (typeof window !== 'undefined' && !['/login', '/register'].includes(window.location.pathname)) {
    window.location.assign('/login?reason=session-expired')
  }
}

apiClient.interceptors.request.use((config) => {
  const token = tokenStore.access()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const request = error.config as InternalAxiosRequestConfig | undefined
    if (error.response?.status !== 401 || !request || request.skipAuthRefresh) {
      return Promise.reject(error)
    }
    if (request._retry) {
      expireSession()
      return Promise.reject(error)
    }

    const refreshToken = tokenStore.refresh()
    if (!refreshToken) {
      expireSession()
      return Promise.reject(error)
    }

    request._retry = true
    try {
      if (!refreshInFlight) {
        refreshInFlight = refreshClient
          .post<TokenResponse>('/auth/refresh', { refresh_token: refreshToken })
          .then(({ data }) => {
            tokenStore.save(data)
            return data.access_token
          })
          .finally(() => {
            refreshInFlight = null
          })
      }
      const newAccessToken = await refreshInFlight
      request.headers.Authorization = `Bearer ${newAccessToken}`
      return apiClient(request)
    } catch (refreshError) {
      expireSession()
      return Promise.reject(refreshError)
    }
  },
)

export const authApi = {
  register: (payload: RegistrationRequest) =>
    apiClient.post<Customer>('/auth/register', payload, { skipAuthRefresh: true }),
  login: (payload: LoginRequest) =>
    apiClient.post<TokenResponse>('/auth/login', payload, { skipAuthRefresh: true }),
  logout: (payload: { refresh_token: string }) =>
    apiClient.post<void>('/auth/logout', payload, { skipAuthRefresh: true }),
  currentCustomer: () => apiClient.get<Customer>('/auth/me'),
}

export const customerApi = {
  getProfile: () => apiClient.get<CustomerProfile>('/customers/me'),
  updateProfile: (payload: CustomerProfileUpdate) =>
    apiClient.patch<CustomerProfile>('/customers/me', payload),
  verifyMockKyc: () => apiClient.post<KycResponse>('/customers/me/kyc/verify'),
}

export const loanApi = {
  checkEligibility: (payload: LoanRequest) =>
    apiClient.post<EligibilityResponse>('/loans/eligibility', payload),
  apply: (payload: LoanRequest, config?: AxiosRequestConfig) =>
    apiClient.post<Loan>('/loans', payload, config),
  list: () => apiClient.get<Loan[]>('/loans'),
  get: (loanId: number) => apiClient.get<Loan>(`/loans/${loanId}`),
  repayments: (loanId: number) => apiClient.get<Repayment[]>(`/loans/${loanId}/repayments`),
  cancel: (loanId: number) => apiClient.post<Loan>(`/loans/${loanId}/cancel`),
}

export function getApiErrorMessage(error: unknown, context?: 'login'): string {
  if (!axios.isAxiosError(error)) return 'Something went wrong. Please try again.'
  if (!error.response) return 'Unable to reach LoanFlow. Check your connection and try again.'

  const { status, data } = error.response
  const detail = data?.detail
  if (status === 422) {
    if (Array.isArray(detail)) {
      return detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join(' · ')
        || 'Please check the information you entered.'
    }
    if (typeof detail === 'object' && detail !== null) {
      return [detail.message, ...(detail.reasons ?? [])].filter(Boolean).join(' ')
    }
    return typeof detail === 'string' ? detail : 'Please check the information you entered.'
  }
  if (status === 400) return typeof detail === 'string' ? detail : 'The request could not be completed.'
  if (status === 401) {
    if (context === 'login') {
      return typeof detail === 'string' ? detail : 'Incorrect email or password.'
    }
    return 'Your session has expired. Please sign in again.'
  }
  if (status === 403) return typeof detail === 'string' ? detail : 'You do not have permission to do that.'
  if (status === 404) return typeof detail === 'string' ? detail : 'The requested information was not found.'
  if (status >= 500) return 'LoanFlow is having trouble right now. Please try again shortly.'
  return typeof detail === 'string' ? detail : 'The request could not be completed.'
}
