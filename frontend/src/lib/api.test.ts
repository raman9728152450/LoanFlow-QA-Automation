import AxiosMockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import {
  apiClient,
  authApi,
  customerApi,
  getApiErrorMessage,
  loanApi,
  refreshClient,
  tokenStore,
} from './api'
import type { CustomerProfile, EligibilityResponse, Loan, Repayment, TokenResponse } from '../types/api'

const apiMock = new AxiosMockAdapter(apiClient)
const refreshMock = new AxiosMockAdapter(refreshClient)

const tokenPair: TokenResponse = {
  access_token: 'fictional-access-token',
  refresh_token: 'fictional-refresh-token',
  token_type: 'bearer',
}

const profile: CustomerProfile = {
  id: 8,
  customer_id: 3,
  full_name: 'Asha Fictional',
  date_of_birth: '1990-04-15',
  phone: '+919876543210',
  address: '123 Example Road, Fictional City',
  monthly_income: '50000.00',
  kyc_status: 'pending',
}

const eligibility: EligibilityResponse = {
  eligible: true,
  reasons: [],
  amount: '100000.00',
  tenure_months: 12,
  annual_interest_rate: '12.0',
  emi: '8884.88',
  total_interest: '6618.56',
  total_payment: '106618.56',
  mock_kyc_status: 'verified',
}

const loan: Loan = {
  id: 17,
  customer_id: 3,
  amount: '100000.00',
  tenure_months: 12,
  annual_interest_rate: '12.0',
  emi: '8884.88',
  total_interest: '6618.56',
  total_payment: '106618.56',
  status: 'approved',
  applied_on: '2026-12-09',
}

const repayments: Repayment[] = [{
  installment_number: 1,
  due_date: '2027-01-09',
  principal_due: '7884.88',
  interest_due: '1000.00',
  total_due: '8884.88',
  status: 'pending',
}]

beforeEach(() => {
  apiMock.reset()
  refreshMock.reset()
  tokenStore.clear()
})

afterEach(() => {
  tokenStore.clear()
})

describe('LoanFlow API contract', () => {
  it('registers a customer and logs in using the backend JSON shapes', async () => {
    const registration = {
      full_name: 'Asha Fictional',
      date_of_birth: '1990-04-15',
      phone: '+919876543210',
      address: '123 Example Road, Fictional City',
      monthly_income: '50000.00',
      email: 'asha.fictional@example.com',
      password: 'Fictional-Password-123',
    }
    apiMock.onPost('/auth/register').reply(201, { id: 3, email: registration.email, is_active: true })
    apiMock.onPost('/auth/login').reply(200, tokenPair)

    await authApi.register(registration)
    const loginPayload = {
      email: registration.email,
      password: registration.password,
    }
    const response = await authApi.login(loginPayload)

    expect(JSON.parse(apiMock.history.post[0].data)).toEqual(registration)
    expect(response.data).toEqual(tokenPair)
    expect(JSON.parse(apiMock.history.post[1].data)).toEqual(loginPayload)
  })

  it('updates the supported customer profile fields and calls mock KYC', async () => {
    apiMock.onPatch('/customers/me').reply(200, { ...profile, address: '456 Fictional Avenue' })
    apiMock.onPost('/customers/me/kyc/verify').reply(200, {
      status: 'verified',
      message: 'Mock KYC verification passed; no external service was contacted',
    })

    const update = await customerApi.updateProfile({ address: '456 Fictional Avenue' })
    const kyc = await customerApi.verifyMockKyc()

    expect(update.data.address).toBe('456 Fictional Avenue')
    expect(apiMock.history.patch[0].url).toBe('/customers/me')
    expect(JSON.parse(apiMock.history.patch[0].data)).toEqual({ address: '456 Fictional Avenue' })
    expect(kyc.data.status).toBe('verified')
    expect(apiMock.history.post[0].url).toBe('/customers/me/kyc/verify')
  })

  it('checks eligibility and applies using amount and tenure only', async () => {
    const payload = { amount: '100000.00', tenure_months: 12 }
    apiMock.onPost('/loans/eligibility').reply(200, eligibility)
    apiMock.onPost('/loans').reply(201, loan)

    const check = await loanApi.checkEligibility(payload)
    const created = await loanApi.apply(payload)

    expect(check.data).toEqual(eligibility)
    expect(created.data).toEqual(loan)
    expect(JSON.parse(apiMock.history.post[0].data)).toEqual(payload)
    expect(JSON.parse(apiMock.history.post[1].data)).toEqual(payload)
  })

  it('lists, opens, loads repayments for, and cancels a customer loan', async () => {
    apiMock.onGet('/loans').reply(200, [loan])
    apiMock.onGet('/loans/17').reply(200, loan)
    apiMock.onGet('/loans/17/repayments').reply(200, repayments)
    apiMock.onPost('/loans/17/cancel').reply(200, { ...loan, status: 'cancelled' })

    const list = await loanApi.list()
    const details = await loanApi.get(17)
    const schedule = await loanApi.repayments(17)
    const cancellation = await loanApi.cancel(17)

    expect(list.data).toEqual([loan])
    expect(details.data.id).toBe(17)
    expect(schedule.data[0].installment_number).toBe(1)
    expect(cancellation.data.status).toBe('cancelled')
    expect(apiMock.history.get.map((request) => request.url)).toEqual([
      '/loans', '/loans/17', '/loans/17/repayments',
    ])
    expect(apiMock.history.post.at(-1)?.url).toBe('/loans/17/cancel')
  })

  it('refreshes an expired access token once and retries the original request', async () => {
    tokenStore.save(tokenPair)
    apiMock.onGet('/auth/me').replyOnce(401)
    apiMock.onGet('/auth/me').reply(200, {
      id: 3,
      email: 'asha.fictional@example.com',
      is_active: true,
    })
    refreshMock.onPost('/auth/refresh').reply(200, {
      access_token: 'fictional-refreshed-access',
      refresh_token: 'fictional-refreshed-refresh',
      token_type: 'bearer',
    })

    const response = await authApi.currentCustomer()

    expect(response.data.id).toBe(3)
    expect(apiMock.history.get).toHaveLength(2)
    expect(apiMock.history.get[1].headers?.Authorization).toBe('Bearer fictional-refreshed-access')
    expect(JSON.parse(refreshMock.history.post[0].data)).toEqual({ refresh_token: tokenPair.refresh_token })
    expect(tokenStore.access()).toBe('fictional-refreshed-access')
  })

  it('sends the refresh token to the secure logout endpoint', async () => {
    apiMock.onPost('/auth/logout').reply(204)

    await authApi.logout({ refresh_token: tokenPair.refresh_token })

    expect(apiMock.history.post[0].url).toBe('/auth/logout')
    expect(JSON.parse(apiMock.history.post[0].data)).toEqual({
      refresh_token: tokenPair.refresh_token,
    })
  })

  it('gives actionable messages for expected backend and network errors', async () => {
    const cases: Array<[number, unknown, string]> = [
      [400, { detail: 'Bad request detail' }, 'Bad request detail'],
      [401, { detail: 'Unauthorized' }, 'Your session has expired. Please sign in again.'],
      [403, { detail: 'Inactive account' }, 'Inactive account'],
      [404, { detail: 'Not found' }, 'Not found'],
      [422, { detail: [{ msg: 'Email is required' }] }, 'Email is required'],
      [429, { detail: 'Too many authentication attempts. Try again later.' }, 'Too many authentication attempts. Try again later.'],
      [500, {}, 'LoanFlow is having trouble right now. Please try again shortly.'],
    ]

    for (const [status, data, expected] of cases) {
      apiMock.onGet('/test-error').reply(status, data)
      await apiClient.get('/test-error', { skipAuthRefresh: true }).then(
        () => { throw new Error(`Expected HTTP ${status} to reject`) },
        (error: unknown) => expect(getApiErrorMessage(error)).toBe(expected),
      )
      apiMock.resetHistory()
      apiMock.resetHandlers()
    }
    apiMock.onGet('/test-network').networkError()
    await apiClient.get('/test-network').then(
      () => { throw new Error('Expected network failure to reject') },
      (error: unknown) => expect(getApiErrorMessage(error)).toContain('Unable to reach LoanFlow'),
    )
    apiMock.resetHandlers()
  })
})
