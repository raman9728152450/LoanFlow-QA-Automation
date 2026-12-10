import type { Locator, Page } from '@playwright/test'

export interface RegistrationDetails {
  fullName: string
  dateOfBirth: string
  phone: string
  address: string
  monthlyIncome: string
  email: string
  password: string
}

export class LandingPage {
  constructor(private readonly page: Page) {}

  async open() {
    await this.page.goto('/')
  }

  async openLogin() {
    await this.page.getByTestId('landing-login').click()
  }

  async openRegistration() {
    await this.page.getByTestId('landing-register').click()
  }

  get calculatorLink() {
    return this.page.getByRole('link', { name: 'Calculate your EMI' })
  }

  get amountSlider() {
    return this.page.getByTestId('emi-amount-slider')
  }

  get tenureSelect() {
    return this.page.getByTestId('emi-tenure-select')
  }

  get emiResult() {
    return this.page.getByTestId('emi-result')
  }
}

export class AuthenticationPage {
  constructor(private readonly page: Page) {}

  async openLogin() {
    await this.page.goto('/login')
  }

  async openRegistration() {
    await this.page.goto('/register')
  }

  async login(email: string, password: string) {
    await this.page.getByTestId('login-email').fill(email)
    await this.page.getByTestId('login-password').fill(password)
    await this.page.getByTestId('login-submit').click()
  }

  async register(customer: RegistrationDetails) {
    await this.page.getByTestId('register-name').fill(customer.fullName)
    await this.page.getByTestId('register-dob').fill(customer.dateOfBirth)
    await this.page.getByTestId('register-phone').fill(customer.phone)
    await this.page.getByTestId('register-address').fill(customer.address)
    await this.page.getByTestId('register-income').fill(customer.monthlyIncome)
    await this.page.getByTestId('register-email').fill(customer.email)
    await this.page.getByTestId('register-password').fill(customer.password)
    await this.page.getByTestId('register-submit').click()
  }

  get loginEmail() {
    return this.page.getByTestId('login-email')
  }

  get loginError(): Locator {
    return this.page.locator('.inline-message')
  }
}

export class WorkspacePage {
  constructor(private readonly page: Page) {}

  async navigate(testId: string) {
    await this.page.getByTestId(testId).click()
  }

  async logout() {
    await this.page.getByTestId('logout-button').click()
  }

  get dashboardHeading() {
    return this.page.getByRole('heading', { name: /Good to see you/ })
  }

  get mobileMenuButton() {
    return this.page.getByRole('button', { name: 'Open navigation' })
  }
}

export class ProfilePage {
  constructor(private readonly page: Page) {}

  async open() {
    await this.page.goto('/profile')
  }

  async save(changes: Partial<Pick<RegistrationDetails, 'fullName' | 'monthlyIncome'>>) {
    if (changes.fullName !== undefined) {
      await this.page.getByTestId('profile-name').fill(changes.fullName)
    }
    if (changes.monthlyIncome !== undefined) {
      await this.page.getByTestId('profile-income').fill(changes.monthlyIncome)
    }
    await this.page.getByTestId('profile-save').click()
    await this.page.getByTestId('profile-success').waitFor({ state: 'visible' })
  }
}

export class KycPage {
  constructor(private readonly page: Page) {}

  async open() {
    await this.page.goto('/kyc')
  }

  async verify() {
    await this.page.getByTestId('kyc-verify').click()
  }
}

export class EligibilityPage {
  constructor(private readonly page: Page) {}

  async open() {
    await this.page.goto('/eligibility')
  }

  async check(amount: string, tenure: string) {
    await this.page.getByTestId('eligibility-amount').fill(amount)
    await this.page.getByTestId('eligibility-tenure').selectOption(tenure)
    await this.page.getByTestId('eligibility-submit').click()
  }
}

export class LoanApplicationPage {
  constructor(private readonly page: Page) {}

  async open() {
    await this.page.goto('/apply')
  }

  async reviewAndConfirm(amount: string, tenure: string) {
    await this.page.getByTestId('apply-amount').fill(amount)
    await this.page.getByTestId('apply-tenure').selectOption(tenure)
    await this.page.getByTestId('application-check').click()
    await this.page.getByTestId('application-review').waitFor()
    await this.page.getByTestId('application-confirmation').check()
    await this.page.getByTestId('application-submit').click()
  }
}

export class LoanDetailsPage {
  constructor(private readonly page: Page) {}

  async open(loanId: string) {
    await this.page.goto(`/loans/${loanId}`)
  }

  async cancel() {
    await this.page.getByTestId('cancel-loan').click()
    await this.page.getByTestId('cancel-confirmation').waitFor()
    await this.page.getByTestId('cancel-confirm').click()
  }
}
