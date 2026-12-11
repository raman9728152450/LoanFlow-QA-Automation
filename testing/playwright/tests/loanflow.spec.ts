import { createHmac, randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'
import {
  AuthenticationPage,
  EligibilityPage,
  KycPage,
  LandingPage,
  LoanApplicationPage,
  LoanDetailsPage,
  ProfilePage,
  WorkspacePage,
  type RegistrationDetails,
} from '../pages/loanflow.pages'

function fictionalCustomer(): RegistrationDetails {
  const suffix = randomUUID().replaceAll('-', '').slice(0, 12)
  return {
    fullName: 'Fictional Journey Customer',
    dateOfBirth: '1990-04-15',
    phone: '+15555550991',
    address: '91 Example Lane, Test City',
    monthlyIncome: '75000.00',
    email: `playwright.${suffix}@example.com`,
    password: 'PlaywrightLoanFlow!2026',
  }
}

async function expectNoHorizontalOverflow(page: import('@playwright/test').Page) {
  const sizes = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    content: document.documentElement.scrollWidth,
  }))
  expect(sizes.content, `horizontal overflow at ${sizes.viewport}px`).toBeLessThanOrEqual(sizes.viewport)
}

function expiredToken(type: 'access' | 'refresh') {
  const secret = process.env.PLAYWRIGHT_TEST_JWT_SECRET
  if (!secret) throw new Error('The isolated runner must provide a test JWT secret.')
  const now = Math.floor(Date.now() / 1000)
  const header = Buffer.from(JSON.stringify({ alg: 'HS256', typ: 'JWT' })).toString('base64url')
  const payload = Buffer.from(JSON.stringify({
    sub: '1',
    type,
    iat: now - 120,
    exp: now - 60,
    iss: 'loanflow-api',
    aud: 'loanflow-client',
  })).toString('base64url')
  const unsignedToken = `${header}.${payload}`
  const signature = createHmac('sha256', secret).update(unsignedToken).digest('base64url')
  return `${unsignedToken}.${signature}`
}

test('landing page navigation and EMI calculator work', async ({ page }) => {
  const landing = new LandingPage(page)
  const documentResponse = await page.goto('/')
  const responseHeaders = documentResponse?.headers()
  expect(responseHeaders?.['x-content-type-options']).toBe('nosniff')
  expect(responseHeaders?.['x-frame-options']).toBe('DENY')
  expect(responseHeaders?.['referrer-policy']).toBe('no-referrer')
  await landing.open()

  await expect(page).toHaveTitle(/LoanFlow/)
  await expect(page.getByRole('heading', { level: 1, name: /Good plans deserve/ })).toBeVisible()
  await expect(page.getByTestId('landing-login')).toBeVisible()
  await expect(page.getByTestId('landing-register')).toBeVisible()

  await landing.calculatorLink.click()
  await expect(page).toHaveURL(/#calculator$/)
  await expect(landing.amountSlider).toBeVisible()
  const initialEstimate = await landing.emiResult.innerText()
  await landing.amountSlider.focus()
  await page.keyboard.press('End')
  await expect(landing.amountSlider).toHaveValue('500000')
  await landing.tenureSelect.selectOption('60')
  await expect(landing.emiResult).not.toHaveText(initialEstimate)

  await landing.openLogin()
  await expect(page).toHaveURL(/\/login$/)
  await landing.open()
  await landing.openRegistration()
  await expect(page).toHaveURL(/\/register$/)
})

test('registration rejects invalid browser input and supports password visibility', async ({ page }) => {
  const auth = new AuthenticationPage(page)
  await auth.openRegistration()

  const name = page.getByTestId('register-name')
  const email = page.getByTestId('register-email')
  const password = page.getByTestId('register-password')
  await name.fill('A')
  await email.fill('not-an-email')
  await password.fill('short')

  const emailIsValid = await email.evaluate((element) => (element as HTMLInputElement).checkValidity())
  const nameIsValid = await name.evaluate((element) => (element as HTMLInputElement).checkValidity())
  const passwordIsValid = await password.evaluate((element) => (element as HTMLInputElement).checkValidity())
  expect(emailIsValid).toBe(false)
  expect(nameIsValid).toBe(false)
  expect(passwordIsValid).toBe(false)

  await page.getByTestId('password-visibility-toggle').click()
  await expect(password).toHaveAttribute('type', 'text')
  await page.getByTestId('password-visibility-toggle').click()
  await expect(password).toHaveAttribute('type', 'password')
  await page.getByTestId('register-submit').click()
  await expect(page).toHaveURL(/\/register$/)
  await expect(page.getByTestId('registration-form')).toBeVisible()
})

test('login shows an error for incorrect credentials', async ({ page }) => {
  const auth = new AuthenticationPage(page)
  await auth.openLogin()
  await auth.login(`missing.${randomUUID()}@example.com`, 'WrongPassword!2026')

  await expect(auth.loginError).toContainText('Incorrect email or password')
  await expect(page).toHaveURL(/\/login$/)
})

test('expired access and refresh tokens still show the session-expired notice', async ({ page }) => {
  await page.goto('/login')
  await page.evaluate(({ accessToken, refreshToken }) => {
    sessionStorage.setItem('loanflow.accessToken', accessToken)
    sessionStorage.setItem('loanflow.refreshToken', refreshToken)
  }, {
    accessToken: expiredToken('access'),
    refreshToken: expiredToken('refresh'),
  })

  await page.goto('/dashboard')
  await expect(page).toHaveURL(/\/login\?reason=session-expired$/)
  await expect(page.getByText('Your session expired. Sign in to continue.')).toBeVisible()
})

test('unauthenticated users are redirected from protected pages', async ({ page }) => {
  await page.goto('/dashboard')
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByTestId('login-form')).toBeVisible()
  await expect(page.getByTestId('auth-loading')).toHaveCount(0)
})

test('complete customer journey from registration through loan cancellation and logout', async ({ page, request }) => {
  const customer = fictionalCustomer()
  const auth = new AuthenticationPage(page)
  const workspace = new WorkspacePage(page)
  const profile = new ProfilePage(page)
  const kyc = new KycPage(page)
  const eligibility = new EligibilityPage(page)
  const application = new LoanApplicationPage(page)
  const loanDetails = new LoanDetailsPage(page)

  await test.step('Register and confirm a new customer starts with an empty dashboard', async () => {
    await auth.openRegistration()
    await auth.register(customer)
    await expect(page).toHaveURL(/\/login$/)
    await expect(page.getByTestId('form-message')).toContainText('Your account is ready')
    await auth.login(customer.email, customer.password)
    await expect(page).toHaveURL(/\/dashboard$/)
    await expect(workspace.dashboardHeading).toContainText('Fictional')
    await expect(page.getByTestId('loans-empty-state')).toBeVisible()
    await expect(page.getByTestId('empty-check-eligibility')).toBeVisible()
  })

  await test.step('Check responsive workspace and mobile navigation', async () => {
    for (const viewport of [
      { width: 1440, height: 900 },
      { width: 768, height: 1024 },
      { width: 390, height: 844 },
    ]) {
      await page.setViewportSize(viewport)
      await expectNoHorizontalOverflow(page)
    }
    await workspace.mobileMenuButton.click()
    await expect(page.getByRole('navigation', { name: 'Customer navigation' })).toBeVisible()
    await page.getByTestId('nav-profile').click()
    await expect(page).toHaveURL(/\/profile$/)
    await expectNoHorizontalOverflow(page)
    await page.setViewportSize({ width: 1440, height: 900 })
  })

  await test.step('Log out, verify session removal and log back in', async () => {
    const previousAccessToken = await page.evaluate(() => sessionStorage.getItem('loanflow.accessToken'))
    expect(previousAccessToken).toBeTruthy()
    await workspace.logout()
    await expect.poll(() => page.evaluate(() => sessionStorage.getItem('loanflow.accessToken'))).toBeNull()
    await expect(page).toHaveURL(/\/(?:login)?$/)
    const revokedAccess = await request.get(`${process.env.PLAYWRIGHT_API_URL}/api/v1/auth/me`, {
      headers: { Authorization: `Bearer ${previousAccessToken}` },
    })
    expect(revokedAccess.status()).toBe(401)
    await page.goto('/dashboard')
    await expect(page).toHaveURL(/\/login$/)

    await auth.login(customer.email, customer.password)
    await expect(page).toHaveURL(/\/dashboard$/)
  })

  await test.step('View and update profile', async () => {
    await profile.open()
    await expect(page.getByTestId('profile-name')).toHaveValue(customer.fullName)
    await profile.save({ fullName: 'Updated Fictional Customer' })
    await expect(page.getByTestId('profile-success')).toContainText('updated successfully')
    await expect(page.getByTestId('profile-name')).toHaveValue('Updated Fictional Customer')
  })

  await test.step('Verify simulated KYC and eligibility rules', async () => {
    await kyc.open()
    await expect(page.getByText('SIMULATED VERIFICATION ONLY')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Run mock verification' })).toBeVisible()
    await kyc.verify()
    await expect(page.getByTestId('kyc-result')).toContainText('Mock KYC verification passed')

    await eligibility.open()
    const amountInput = page.getByTestId('eligibility-amount')
    await amountInput.fill('9999')
    const belowMinimumIsValid = await amountInput.evaluate((element) => (element as HTMLInputElement).checkValidity())
    expect(belowMinimumIsValid).toBe(false)
    await page.getByTestId('eligibility-submit').click()
    await expect(page.getByTestId('eligibility-result')).toHaveCount(0)

    await profile.open()
    await profile.save({ monthlyIncome: '14999.99' })
    await eligibility.open()
    await eligibility.check('10000', '6')
    await expect(page.getByTestId('eligibility-result')).toContainText('not eligible just yet')
    await expect(page.getByTestId('eligibility-result')).toContainText('Monthly income must be at least INR 15000.00')

    await profile.open()
    await profile.save({ monthlyIncome: '75000.00' })
    await kyc.open()
    await kyc.verify()
    await expect(page.getByTestId('kyc-result')).toContainText('Mock KYC verification passed')
    await eligibility.open()
    await eligibility.check('10000', '6')
    await expect(page.getByTestId('eligibility-result')).toContainText('You meet the current criteria')
    await expect(page.getByTestId('eligibility-result')).toContainText('₹1,725.48')
  })

  let loanId = ''
  await test.step('Review and submit an eligible loan application', async () => {
    await page.getByTestId('eligibility-apply').click()
    await expect(page).toHaveURL(/\/apply$/)
    await application.reviewAndConfirm('10000', '6')
    await expect(page.getByTestId('application-success')).toContainText('APPLICATION SUBMITTED')
    const loanLink = page.getByTestId('view-created-loan')
    const href = await loanLink.getAttribute('href')
    expect(href).toMatch(/^\/loans\/\d+$/)
    loanId = href!.split('/').at(-1)!
  })

  await test.step('Review dashboard, loan details and six installments', async () => {
    await loanDetails.open(loanId)
    await expect(page.getByRole('heading', { name: 'Your loan details' })).toBeVisible()
    await expect(page.getByTestId('repayment-row-1')).toBeVisible()
    await expect(page.locator('[data-testid^="repayment-row-"]')).toHaveCount(6)

    await workspace.navigate('nav-dashboard')
    await expect(page.getByTestId(`loan-row-${loanId}`)).toBeVisible()
    await page.getByTestId(`loan-row-${loanId}`).click()
    await expect(page).toHaveURL(new RegExp(`/loans/${loanId}$`))
  })

  await test.step('Confirm cancellation updates the loan and schedule', async () => {
    await loanDetails.cancel()
    await expect(page.getByTestId('loan-cancelled-message')).toContainText('Loan cancelled')
    const repaymentRows = page.locator('[data-testid^="repayment-row-"]')
    await expect(repaymentRows).toHaveCount(6)
    for (const row of await repaymentRows.all()) {
      await expect(row).toContainText('cancelled')
    }
  })

  await test.step('Log out and block further access to protected routes', async () => {
    await workspace.logout()
    await expect.poll(() => page.evaluate(() => sessionStorage.getItem('loanflow.accessToken'))).toBeNull()
    await expect(page).toHaveURL(/\/(?:login)?$/)
    await page.goto(`/loans/${loanId}`)
    await expect(page).toHaveURL(/\/login$/)
  })
})

test('landing page remains usable at desktop, tablet and mobile widths', async ({ page }) => {
  const landing = new LandingPage(page)
  for (const viewport of [
    { width: 1440, height: 900 },
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(viewport)
    await landing.open()
    await expect(page.getByRole('heading', { level: 1, name: /Good plans deserve/ })).toBeVisible()
    await expectNoHorizontalOverflow(page)
  }
})
