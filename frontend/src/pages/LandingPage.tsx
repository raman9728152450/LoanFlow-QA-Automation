import { useMemo, useState } from 'react'
import {
  ArrowDownRight,
  ArrowRight,
  BadgeCheck,
  Check,
  ChevronDown,
  CirclePercent,
  Clock3,
  ShieldCheck,
  Sparkles,
  Wallet,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { CURRENT_YEAR, formatINR } from '../lib/format'

const MIN_AMOUNT = 10_000
const MAX_AMOUNT = 500_000
const RATE = 0.12

function calculateEmi(amount: number, months: number) {
  const monthlyRate = RATE / 12
  return amount * monthlyRate * (1 + monthlyRate) ** months / ((1 + monthlyRate) ** months - 1)
}

export function LandingPage() {
  const [amount, setAmount] = useState(200_000)
  const [months, setMonths] = useState(24)
  const emi = useMemo(() => calculateEmi(amount, months), [amount, months])
  const benefits = [
    { icon: Clock3, title: 'A clear path forward', text: 'Know your estimated monthly payment before you apply.' },
    { icon: CirclePercent, title: 'Simple, transparent terms', text: 'One easy-to-understand rate with no surprises in the numbers.' },
    { icon: ShieldCheck, title: 'Your information, protected', text: 'A secure personal dashboard keeps your loan details in one place.' },
  ]

  return (
    <div className="landing min-h-screen">
      <header className="landing-nav">
        <Link to="/" className="brand brand-dark" aria-label="LoanFlow home">
          <span className="brand-mark"><Wallet size={20} /></span>
          <span>Loan<span className="brand-flow">Flow</span></span>
        </Link>
        <nav className="landing-links" aria-label="Main navigation">
          <a href="#benefits">Why LoanFlow</a>
          <a href="#calculator">EMI calculator</a>
        </nav>
        <div className="landing-auth">
          <Link className="button button-quiet" to="/login" data-testid="landing-login">Log in</Link>
          <Link className="button button-primary button-small" to="/register" data-testid="landing-register">Create account</Link>
        </div>
      </header>

      <main>
        <section className="hero-section">
          <div className="hero-copy">
            <div className="hero-tag"><Sparkles size={14} /> A more thoughtful way to borrow</div>
            <h1>Good plans deserve<br /><span>a little momentum.</span></h1>
            <p>Personal loans made easier to understand, easier to manage, and designed around your next step.</p>
            <div className="hero-actions">
              <Link to="/register" className="button button-primary" data-testid="hero-apply">
                Explore your loan <ArrowRight size={17} />
              </Link>
              <a className="text-link" href="#calculator">Calculate your EMI <ArrowDownRight size={16} /></a>
            </div>
            <div className="hero-trust"><ShieldCheck size={16} /> Private by design <span /> No hidden steps</div>
          </div>
          <div className="hero-visual" aria-label="LoanFlow personal loan illustration">
            <div className="hero-orbit orbit-one" />
            <div className="hero-orbit orbit-two" />
            <div className="hero-glow" />
            <div className="hero-float float-check"><span><Check size={16} /></span><div><b>Simple application</b><small>Just the essentials</small></div></div>
            <div className="hero-loan-card">
              <div className="loan-card-head"><span className="loan-card-icon"><Wallet size={18} /></span><span className="card-kicker">PERSONAL LOAN</span><span className="card-dots">•••</span></div>
              <div className="loan-card-label">Your next step, supported</div>
              <div className="loan-card-amount">₹2,00,000</div>
              <div className="loan-card-rule" />
              <div className="loan-card-grid"><span>Estimated EMI<b>₹9,415 <small>/ month</small></b></span><span>Interest rate<b>12% <small>p.a.</small></b></span></div>
              <div className="loan-card-footer"><span><BadgeCheck size={15} /> Transparent by design</span><span className="card-chip">LOANFLOW</span></div>
            </div>
            <div className="hero-float float-approved"><span><Check size={15} /></span><div><b>Clear from day one</b><small>Track every step</small></div></div>
            <div className="hero-disclaimer">Illustrative estimate · 12% annual rate</div>
          </div>
        </section>

        <section className="stats-strip" aria-label="Loan terms">
          <div><span>Flexible amounts</span><b>₹10,000 — ₹5,00,000</b></div>
          <div><span>Choose your timeline</span><b>6 — 60 months</b></div>
          <div><span>One transparent rate</span><b>12% annual interest</b></div>
          <div className="stats-note"><ShieldCheck size={17} /> A simulated experience with fictional data</div>
        </section>

        <section className="benefits-section content-width" id="benefits">
          <div className="section-intro">
            <div className="eyebrow">LOANFLOW, YOUR WAY</div>
            <h2>Money should move<br />you forward.</h2>
            <p>Thoughtful tools and clear information to help you make a confident decision.</p>
          </div>
          <div className="benefit-grid">
            {benefits.map(({ icon: Icon, title, text }, index) => (
              <article className="benefit-card" key={title}>
                <span className={`benefit-icon benefit-icon-${index}`}><Icon size={20} /></span>
                <h3>{title}</h3>
                <p>{text}</p>
                <ChevronDown className="benefit-arrow" size={17} />
              </article>
            ))}
          </div>
        </section>

        <section className="calculator-section" id="calculator">
          <div className="calculator-inner content-width">
            <div className="calculator-copy">
              <div className="eyebrow eyebrow-light">PLAN WITH CONFIDENCE</div>
              <h2>See the numbers<br />before you begin.</h2>
              <p>Adjust your amount and timeline to get a quick monthly estimate. Your actual offer is confirmed through the LoanFlow API.</p>
              <div className="calc-note"><ShieldCheck size={16} /> Estimate based on 12% annual interest</div>
            </div>
            <div className="calculator-card">
              <div className="calc-card-heading"><div><span className="calc-label">LOAN AMOUNT</span><strong>{formatINR(amount)}</strong></div><span className="calc-soft-icon"><Wallet size={18} /></span></div>
              <input
                type="range"
                min={MIN_AMOUNT}
                max={MAX_AMOUNT}
                step={5_000}
                value={amount}
                onChange={(event) => setAmount(Number(event.target.value))}
                aria-label="Loan amount"
                data-testid="emi-amount-slider"
              />
              <div className="range-labels"><span>₹10,000</span><span>₹5,00,000</span></div>
              <div className="calc-tenure"><div><span className="calc-label">REPAYMENT PERIOD</span><strong>{months} months</strong></div><select value={months} aria-label="Repayment period" onChange={(event) => setMonths(Number(event.target.value))} data-testid="emi-tenure-select">
                {[6, 12, 18, 24, 36, 48, 60].map((tenure) => <option key={tenure} value={tenure}>{tenure} months</option>)}
              </select></div>
              <div className="emi-total"><span>Estimated monthly EMI</span><b data-testid="emi-result">{formatINR(emi)}<small> / month</small></b></div>
              <Link to="/register" className="button button-primary button-full" data-testid="calculator-apply">Get started <ArrowRight size={17} /></Link>
              <p className="calc-footnote">For illustration only. This is not a loan offer or approval.</p>
            </div>
          </div>
        </section>

        <section className="closing-cta content-width">
          <div className="cta-mark"><Sparkles size={19} /></div>
          <div><h2>Your next chapter starts with a plan.</h2><p>Get a clearer view of your borrowing options in just a few steps.</p></div>
          <Link className="button button-dark" to="/register" data-testid="closing-apply">Apply now <ArrowRight size={16} /></Link>
        </section>
      </main>
      <footer className="landing-footer">
        <Link to="/" className="brand brand-dark"><span className="brand-mark"><Wallet size={17} /></span><span>Loan<span className="brand-flow">Flow</span></span></Link>
        <span>© {CURRENT_YEAR} LoanFlow · A fictional Phase 2 demo</span>
        <span className="footer-demo"><ShieldCheck size={14} /> No real financial services</span>
      </footer>
    </div>
  )
}
