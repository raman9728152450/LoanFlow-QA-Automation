import { useState, type FormEvent } from 'react'
import { ArrowRight, BadgeCheck, CircleHelp, Info, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { getApiErrorMessage, loanApi } from '../lib/api'
import type { EligibilityResponse } from '../types/api'
import { Field, InlineMessage, PageHeading } from '../components/ui'
import { formatINR } from '../lib/format'

export function EligibilityPage() {
  const [amount, setAmount] = useState('100000')
  const [tenure, setTenure] = useState('12')
  const [result, setResult] = useState<EligibilityResponse | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setResult(null)
    setBusy(true)
    try {
      const { data } = await loanApi.checkEligibility({ amount, tenure_months: Number(tenure) })
      setResult(data)
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page-stack">
      <PageHeading eyebrow="YOUR NEXT STEP" title="Check your eligibility" description="Explore a loan amount and repayment term that work for your plans." />
      <div className="eligibility-layout">
        <section className="panel eligibility-form-panel">
          <div className="panel-heading"><div><h2>Tell us what you’re considering</h2><p>Your existing profile is checked by the LoanFlow API.</p></div><span className="panel-heading-icon"><CircleHelp size={18} /></span></div>
          {error && <InlineMessage>{error}</InlineMessage>}
          <form className="form-stack" onSubmit={submit} data-testid="eligibility-form">
            <Field label="Loan amount (₹)" id="eligibility-amount" hint="Choose an amount from ₹10,000 to ₹5,00,000.">
              <input id="eligibility-amount" type="number" inputMode="decimal" min="10000" max="500000" step="1000" required value={amount} onChange={(event) => setAmount(event.target.value)} data-testid="eligibility-amount" />
            </Field>
            <Field label="Repayment period" id="eligibility-tenure" hint="Select between 6 and 60 months.">
              <select id="eligibility-tenure" required value={tenure} onChange={(event) => setTenure(event.target.value)} data-testid="eligibility-tenure">
                {[6, 12, 18, 24, 36, 48, 60].map((months) => <option value={months} key={months}>{months} months</option>)}
              </select>
            </Field>
            <div className="eligibility-rule-note"><Info size={16} /><span>Eligibility uses your saved income, age, and mock KYC status. Minimum monthly income is ₹15,000.</span></div>
            <button type="submit" className="button button-primary button-full" disabled={busy} data-testid="eligibility-submit">
              {busy ? <><span className="spinner spinner-white" /> Checking your options…</> : <>Check eligibility <ArrowRight size={17} /></>}
            </button>
          </form>
        </section>
        <aside className="eligibility-side">
          <div className="eligibility-side-icon"><ShieldCheck size={21} /></div>
          <span className="eyebrow">CLEAR, UPFRONT TERMS</span>
          <h3>Here’s what’s considered.</h3>
          <ul className="requirements-list">
            <li><span><BadgeCheck size={15} /></span> At least 18 years old</li>
            <li><span><BadgeCheck size={15} /></span> Monthly income of ₹15,000+</li>
            <li><span><BadgeCheck size={15} /></span> Mock KYC profile verified</li>
            <li><span><BadgeCheck size={15} /></span> Loan term from 6–60 months</li>
          </ul>
          <Link to="/profile" className="subtle-link">Review your profile <ArrowRight size={14} /></Link>
        </aside>
      </div>

      {result && (
        <section className={`eligibility-result ${result.eligible ? 'result-good' : 'result-review'}`} data-testid="eligibility-result" aria-live="polite">
          <div className="result-heading">
            <span className="result-icon">{result.eligible ? <BadgeCheck size={23} /> : <Info size={23} />}</span>
            <div><span className="eyebrow">{result.eligible ? 'ELIGIBILITY CHECK COMPLETE' : 'A FEW THINGS TO REVIEW'}</span><h2>{result.eligible ? 'You meet the current criteria.' : 'You’re not eligible just yet.'}</h2><p>{result.eligible ? 'These are estimates based on the information you provided.' : 'Review the items below, then update your profile if needed.'}</p></div>
          </div>
          {result.eligible ? (
            <div className="result-breakdown">
              <div><span>Requested amount</span><strong>{formatINR(result.amount)}</strong></div>
              <div><span>Estimated monthly EMI</span><strong>{formatINR(result.emi)}</strong></div>
              <div><span>Total interest</span><strong>{formatINR(result.total_interest)}</strong></div>
              <div><span>Annual interest rate</span><strong>{result.annual_interest_rate}% p.a.</strong></div>
              <Link to="/apply" state={{ amount, tenure }} className="button button-primary" data-testid="eligibility-apply">Continue to application <ArrowRight size={16} /></Link>
            </div>
          ) : (
            <ul className="reason-list">{result.reasons.map((reason) => <li key={reason}><span>!</span>{reason}</li>)}</ul>
          )}
          <div className="result-disclaimer"><Info size={14} /> This API result is a fictional simulation, not a financial offer or approval.</div>
        </section>
      )}
    </div>
  )
}
