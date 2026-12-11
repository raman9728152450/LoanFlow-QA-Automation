import { useState, type FormEvent, type ReactNode } from 'react'
import { ArrowLeft, Eye, EyeOff, ShieldCheck, Wallet } from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/context'
import { getApiErrorMessage } from '../lib/api'
import { MAX_DATE_INPUT } from '../lib/format'
import { Field, InlineMessage } from '../components/ui'

function AuthFrame({ children, mode }: { children: ReactNode; mode: 'login' | 'register' }) {
  return (
    <div className="auth-page">
      <div className="auth-form-side">
        <Link className="brand brand-dark auth-brand" to="/"><span className="brand-mark"><Wallet size={19} /></span><span>Loan<span className="brand-flow">Flow</span></span></Link>
        <div className="auth-form-wrap">
          <Link to="/" className="back-link"><ArrowLeft size={15} /> Back to home</Link>
          {children}
        </div>
        <div className="auth-footnote"><ShieldCheck size={15} /> Your information stays private and secure.</div>
      </div>
      <aside className="auth-aside">
        <div className="auth-aside-orb" />
        <div className="auth-aside-content">
          <div className="eyebrow eyebrow-light">A LITTLE MORE CLARITY</div>
          <h2>{mode === 'login' ? 'Good to have you back.' : 'Make room for what’s next.'}</h2>
          <p>{mode === 'login'
            ? 'Your loan journey, details, and next steps are all right where you left them.'
            : 'Create your account to explore a personal loan with clear terms and helpful tools.'}</p>
          <div className="auth-promise"><span><ShieldCheck size={17} /></span><div><b>A safer, simpler experience</b><small>Only the details your account needs.</small></div></div>
        </div>
        <div className="auth-aside-bottom">LoanFlow <span>·</span> A fictional fintech demo</div>
      </aside>
    </div>
  )
}

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const routeState = location.state as { from?: string; registered?: boolean; email?: string } | null
  const [email, setEmail] = useState(routeState?.email ?? '')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const expired = new URLSearchParams(location.search).get('reason') === 'session-expired'
  const logoutUnconfirmed = new URLSearchParams(location.search).get('reason') === 'logout-unconfirmed'

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      await login(email, password)
      const destination = routeState?.from ?? '/dashboard'
      navigate(destination, { replace: true })
    } catch (submitError) {
      setError(getApiErrorMessage(submitError, 'login'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame mode="login">
      <div className="auth-heading">
        <span className="eyebrow">WELCOME BACK</span>
        <h1>Sign in to LoanFlow</h1>
        <p>Pick up right where you left off.</p>
      </div>
      {expired && <InlineMessage tone="info">Your session expired. Sign in to continue.</InlineMessage>}
      {logoutUnconfirmed && <InlineMessage tone="info">You are signed out on this device, but server session revocation could not be confirmed.</InlineMessage>}
      {routeState?.registered && <InlineMessage tone="success">Your account is ready. Sign in to continue.</InlineMessage>}
      {error && <InlineMessage>{error}</InlineMessage>}
      <form className="form-stack" onSubmit={submit} data-testid="login-form">
        <Field label="Email address" id="login-email">
          <input id="login-email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" data-testid="login-email" />
        </Field>
        <Field label="Password" id="login-password">
          <div className="password-wrap">
            <input id="login-password" type={showPassword ? 'text' : 'password'} autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password" data-testid="login-password" />
            <button type="button" className="password-toggle" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(!showPassword)} data-testid="password-visibility-toggle">{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button>
          </div>
        </Field>
        <button className="button button-primary button-full" type="submit" disabled={busy} data-testid="login-submit">
          {busy ? <><span className="spinner spinner-white" /> Signing in…</> : 'Sign in'}
        </button>
      </form>
      <p className="auth-switch">New to LoanFlow? <Link to="/register">Create an account</Link></p>
      <div className="demo-caption"><ShieldCheck size={14} /> Demo only · use fictional information</div>
    </AuthFrame>
  )
}

export function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setBusy(true)
    const form = new FormData(event.currentTarget)
    const payload = {
      full_name: String(form.get('full_name')).trim(),
      date_of_birth: String(form.get('date_of_birth')),
      phone: String(form.get('phone')).trim(),
      address: String(form.get('address')).trim(),
      monthly_income: String(form.get('monthly_income')),
      email: String(form.get('email')).trim(),
      password: String(form.get('password')),
    }
    try {
      await register(payload)
      navigate('/login', {
        replace: true,
        state: { registered: true, email: payload.email },
      })
    } catch (submitError) {
      setError(getApiErrorMessage(submitError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame mode="register">
      <div className="auth-heading">
        <span className="eyebrow">LET’S GET STARTED</span>
        <h1>Create your account</h1>
        <p>A few details to make your LoanFlow account yours.</p>
      </div>
      {error && <InlineMessage>{error}</InlineMessage>}
      <form className="form-stack register-form" onSubmit={submit} data-testid="registration-form">
        <Field label="Full name" id="register-name">
          <input id="register-name" name="full_name" required minLength={2} maxLength={150} autoComplete="name" placeholder="Your full name" data-testid="register-name" />
        </Field>
        <div className="form-grid">
          <Field label="Date of birth" id="register-dob">
            <input id="register-dob" name="date_of_birth" type="date" required max={MAX_DATE_INPUT} data-testid="register-dob" />
          </Field>
          <Field label="Phone number" id="register-phone">
            <input id="register-phone" name="phone" type="tel" required pattern="^\+?[0-9][0-9\- ]{7,18}$" autoComplete="tel" placeholder="+91 98765 43210" data-testid="register-phone" />
          </Field>
        </div>
        <Field label="Address" id="register-address">
          <input id="register-address" name="address" required minLength={5} maxLength={500} autoComplete="street-address" placeholder="Street, city, postal code" data-testid="register-address" />
        </Field>
        <div className="form-grid">
          <Field label="Monthly income (₹)" id="register-income" hint="Eligibility requires ₹15,000 or more per month.">
            <input id="register-income" name="monthly_income" type="number" min="0.01" step="0.01" required placeholder="50000" data-testid="register-income" />
          </Field>
          <Field label="Email address" id="register-email">
            <input id="register-email" name="email" type="email" required autoComplete="email" placeholder="you@example.com" data-testid="register-email" />
          </Field>
        </div>
        <Field label="Password" id="register-password" hint="Use at least 8 characters.">
          <div className="password-wrap">
            <input id="register-password" name="password" type={showPassword ? 'text' : 'password'} required minLength={8} maxLength={128} autoComplete="new-password" placeholder="Create a password" data-testid="register-password" />
            <button type="button" className="password-toggle" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(!showPassword)} data-testid="password-visibility-toggle">{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button>
          </div>
        </Field>
        <p className="form-legal">By continuing, you create a fictional demo account. No real financial account is opened.</p>
        <button className="button button-primary button-full" type="submit" disabled={busy} data-testid="register-submit">
          {busy ? <><span className="spinner spinner-white" /> Creating account…</> : 'Create account'}
        </button>
      </form>
      <p className="auth-switch">Already have an account? <Link to="/login">Sign in</Link></p>
    </AuthFrame>
  )
}
