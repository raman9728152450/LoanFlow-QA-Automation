import { useRef, useState, type FormEvent } from 'react'
import { ArrowRight, BadgeCheck, Check, ClipboardCheck, Info, LockKeyhole } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { getApiErrorMessage, loanApi } from '../lib/api'
import type { EligibilityResponse, Loan } from '../types/api'
import { Field, InlineMessage, PageHeading } from '../components/ui'
import { formatINR } from '../lib/format'

interface ApplyState {
  amount?: string
  tenure?: string
}

export function ApplyPage() {
  const location = useLocation()
  const suggested = (location.state as ApplyState | null) ?? {}
  const [amount, setAmount] = useState(suggested.amount ?? '100000')
  const [tenure, setTenure] = useState(suggested.tenure ?? '12')
  const [eligibility, setEligibility] = useState<EligibilityResponse | null>(null)
  const [application, setApplication] = useState<Loan | null>(null)
  const [error, setError] = useState('')
  const [checking, setChecking] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [reviewAccepted, setReviewAccepted] = useState(false)
  const submissionLock = useRef(false)

  async function check(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setEligibility(null)
    setReviewAccepted(false)
    setChecking(true)
    try {
      const { data } = await loanApi.checkEligibility({ amount, tenure_months: Number(tenure) })
      setEligibility(data)
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setChecking(false)
    }
  }

  async function submitApplication() {
    if (!eligibility?.eligible || !reviewAccepted || submissionLock.current) return
    submissionLock.current = true
    setSubmitting(true)
    setError('')
    try {
      const { data } = await loanApi.apply({ amount, tenure_months: Number(tenure) })
      setApplication(data)
    } catch (requestError) {
      submissionLock.current = false
      setError(getApiErrorMessage(requestError))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="page-stack">
      <PageHeading eyebrow="LOAN APPLICATION" title="Let’s make a plan." description="Choose your amount, review the actual API estimate, and confirm your application." />
      {error && <InlineMessage>{error}</InlineMessage>}
      {application ? (
        <section className="application-success" data-testid="application-success">
          <span className="application-success-icon"><Check size={28} /></span>
          <span className="eyebrow">APPLICATION SUBMITTED</span>
          <h2>Your LoanFlow application is ready.</h2>
          <p>Loan #{application.id} was returned by the API with status <b>{application.status}</b>. This is a rules-only Phase 1 simulation.</p>
          <div className="success-summary">
            <div><span>Loan amount</span><b>{formatINR(application.amount)}</b></div>
            <div><span>Monthly EMI</span><b>{formatINR(application.emi)}</b></div>
            <div><span>Term</span><b>{application.tenure_months} months</b></div>
          </div>
          <Link className="button button-primary" to={`/loans/${application.id}`} data-testid="view-created-loan">View loan details <ArrowRight size={16} /></Link>
          <Link className="subtle-link" to="/dashboard">Back to dashboard</Link>
        </section>
      ) : (
        <div className="apply-layout">
          <section className="panel apply-form-panel">
            <div className="steps-row" aria-label="Application steps">
              <span className="step-active"><b>1</b> Choose loan</span><i /><span className={eligibility?.eligible ? 'step-active' : ''}><b>2</b> Review & confirm</span><i /><span><b>3</b> Submitted</span>
            </div>
            <form className="form-stack" onSubmit={check} data-testid="application-form">
              <Field label="Loan amount (₹)" id="apply-amount" hint="From ₹10,000 up to ₹5,00,000.">
                <input id="apply-amount" type="number" min="10000" max="500000" step="1000" required value={amount} onChange={(event) => { setAmount(event.target.value); setEligibility(null); setReviewAccepted(false) }} data-testid="apply-amount" />
              </Field>
              <Field label="Repayment period" id="apply-tenure">
                <select id="apply-tenure" required value={tenure} onChange={(event) => { setTenure(event.target.value); setEligibility(null); setReviewAccepted(false) }} data-testid="apply-tenure">
                  {[6, 12, 18, 24, 36, 48, 60].map((months) => <option value={months} key={months}>{months} months</option>)}
                </select>
              </Field>
              <button type="submit" className="button button-primary button-full" disabled={checking} data-testid="application-check">
                {checking ? <><span className="spinner spinner-white" /> Getting your estimate…</> : <>Check and review <ArrowRight size={17} /></>}
              </button>
            </form>
            {eligibility && (
              eligibility.eligible ? (
                <div className="application-review" data-testid="application-review">
                  <div className="review-title"><span><ClipboardCheck size={18} /></span><div><h3>Review your loan</h3><p>Your estimate is based on the eligibility API response.</p></div></div>
                  <div className="review-rows">
                    <div><span>Loan amount</span><b>{formatINR(eligibility.amount)}</b></div>
                    <div><span>Repayment period</span><b>{eligibility.tenure_months} months</b></div>
                    <div><span>Annual interest rate</span><b>{eligibility.annual_interest_rate}% p.a.</b></div>
                    <div className="review-primary"><span>Estimated monthly EMI</span><b>{formatINR(eligibility.emi)}</b></div>
                    <div><span>Total interest</span><b>{formatINR(eligibility.total_interest)}</b></div>
                    <div><span>Total repayment</span><b>{formatINR(eligibility.total_payment)}</b></div>
                  </div>
                  <label className="review-consent"><input type="checkbox" checked={reviewAccepted} onChange={(event) => setReviewAccepted(event.target.checked)} data-testid="application-confirmation" /><span>I understand this is a fictional, rules-only simulation—not a real lending decision.</span></label>
                  <button type="button" className="button button-dark button-full" onClick={submitApplication} disabled={!reviewAccepted || submitting} data-testid="application-submit">
                    {submitting ? <><span className="spinner spinner-white" /> Submitting once…</> : <>Confirm application <ArrowRight size={16} /></>}
                  </button>
                </div>
              ) : (
                <div className="application-ineligible" data-testid="application-ineligible">
                  <InlineMessage>Eligibility requirements were not met.</InlineMessage>
                  <ul className="reason-list">{eligibility.reasons.map((reason) => <li key={reason}><span>!</span>{reason}</li>)}</ul>
                  <Link to="/profile" className="subtle-link">Review profile details <ArrowRight size={14} /></Link>
                </div>
              )
            )}
          </section>
          <aside className="apply-aside">
            <span className="apply-aside-icon"><BadgeCheck size={21} /></span><span className="eyebrow">BEFORE YOU CONTINUE</span>
            <h3>What you can expect</h3>
            <ul className="apply-points">
              <li><Check size={15} /> 12% annual interest for estimates</li>
              <li><Check size={15} /> Repayment schedule created by the API</li>
              <li><Check size={15} /> View or cancel from your dashboard</li>
            </ul>
            <div className="apply-note"><Info size={15} /><span>Submitting creates a mock-approved loan when the backend says you’re eligible. No lender is contacted.</span></div>
            <div className="apply-security"><LockKeyhole size={15} /> Your application uses your signed-in account.</div>
          </aside>
        </div>
      )}
    </div>
  )
}
