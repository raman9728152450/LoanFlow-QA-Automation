export type Money = string

export interface Customer {
  id: number
  email: string
  is_active: boolean
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: 'bearer' | string
}

export interface RegistrationRequest {
  full_name: string
  date_of_birth: string
  phone: string
  address: string
  monthly_income: string
  email: string
  password: string
}

export interface LoginRequest {
  email: string
  password: string
}

export interface CustomerProfile {
  id: number
  customer_id: number
  full_name: string
  date_of_birth: string
  phone: string
  address: string
  monthly_income: Money
  kyc_status: string
}

export type CustomerProfileUpdate = Partial<
  Pick<CustomerProfile, 'full_name' | 'date_of_birth' | 'phone' | 'address' | 'monthly_income'>
>

export interface KycResponse {
  status: string
  message: string
}

export interface LoanRequest {
  amount: string
  tenure_months: number
}

export interface EligibilityResponse {
  eligible: boolean
  reasons: string[]
  amount: Money
  tenure_months: number
  annual_interest_rate: Money
  emi: Money
  total_interest: Money
  total_payment: Money
  mock_kyc_status: string
}

export interface Loan {
  id: number
  customer_id: number
  amount: Money
  tenure_months: number
  annual_interest_rate: Money
  emi: Money
  total_interest: Money
  total_payment: Money
  status: string
  applied_on: string
}

export interface Repayment {
  installment_number: number
  due_date: string
  principal_due: Money
  interest_due: Money
  total_due: Money
  status: string
}
