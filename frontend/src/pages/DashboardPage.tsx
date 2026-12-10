import { useEffect, useState } from 'react'
import {
  ArrowRight,
  BadgeCheck,
  CalendarDays,
  CirclePlus,
  IndianRupee,
  MoveUpRight,
  ShieldCheck,
  WalletCards,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { customerApi, getApiErrorMessage, loanApi } from '../lib/api'
import type { CustomerProfile, Loan } from '../types/api'
import { InlineMessage, LoadingBlock, PageHeading, StatusPill } from '../components/ui'
import { formatINR } from '../lib/format'

export function DashboardPage() {
  const [profile, setProfile] = useState<CustomerProfile | null>(null)
  const [loans, setLoans] = useState<Loan[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([customerApi.getProfile(), loanApi.list()])
      .then(([profileResponse, loanResponse]) => {
        if (!active) return
        setProfile(profileResponse.data)
        setLoans(loanResponse.data)
      })
      .catch((requestError: unknown) => {
        if (active) setError(getApiErrorMessage(requestError))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [])

  const activeLoans = loans.filter((loan) => loan.status !== 'cancelled')
  const totalBorrowed = activeLoans.reduce((sum, loan) => sum + Number(loan.amount), 0)
  const nextLoan = loans[0]

  return (
    <div className="page-stack">
      <PageHeading
        eyebrow="YOUR FINANCIAL HOME"
        title={`Good to see you${profile?.full_name ? `, ${profile.full_name.split(' ')[0]}` : ''}.`}
        description="A clear view of your loan journey, all in one place."
        action={<Link className="button button-primary" to="/apply" data-testid="dashboard-apply"><CirclePlus size={17} /> Start an application</Link>}
      />
      {error && <InlineMessage>{error}</InlineMessage>}
      {loading ? <LoadingBlock label="Loading your dashboard…" /> : (
        <>
          <section className="welcome-banner">
            <div className="welcome-copy">
              <span className="welcome-icon"><IndianRupee size={19} /></span>
              <div><span className="banner-overline">YOUR LOANFLOW SNAPSHOT</span><h2>Small steps add up to big things.</h2><p>Keep track of your applications and stay in control of every detail.</p></div>
            </div>
            <div className="welcome-art" aria-hidden="true"><div className="welcome-ring ring-a" /><div className="welcome-ring ring-b" /><WalletCards size={63} strokeWidth={1} /></div>
          </section>

          <section className="metric-grid" aria-label="Loan summary">
            <article className="metric-card"><span className="metric-icon metric-navy"><WalletCards size={18} /></span><span className="metric-label">Total loan amount</span><strong>{formatINR(totalBorrowed)}</strong><small>Across {activeLoans.length} active loan{activeLoans.length === 1 ? '' : 's'}</small></article>
            <article className="metric-card"><span className="metric-icon metric-green"><BadgeCheck size={18} /></span><span className="metric-label">KYC status</span><strong className="metric-status">{profile?.kyc_status ?? '—'}</strong><small>{profile?.kyc_status === 'verified' ? 'Mock verification complete' : 'One quick step to get started'}</small></article>
            <article className="metric-card"><span className="metric-icon metric-blue"><CalendarDays size={18} /></span><span className="metric-label">Latest application</span><strong>{nextLoan ? new Date(`${nextLoan.applied_on}T00:00:00`).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : 'Not yet'}</strong><small>{nextLoan ? `Loan #${nextLoan.id}` : 'Your first application awaits'}</small></article>
          </section>

          <section className="panel loans-panel">
            <div className="panel-heading"><div><span className="eyebrow">YOUR ACCOUNT</span><h2>Loan applications</h2></div><Link className="subtle-link" to="/apply">Explore a loan <ArrowRight size={15} /></Link></div>
            {loans.length === 0 ? (
              <div className="empty-state" data-testid="loans-empty-state">
                <span className="empty-icon"><WalletCards size={24} /></span>
                <h3>Your loan journey starts here</h3>
                <p>You don’t have any applications yet. Check your eligibility and explore your options.</p>
                <Link to="/eligibility" className="button button-primary button-small" data-testid="empty-check-eligibility">Check eligibility <ArrowRight size={15} /></Link>
              </div>
            ) : (
              <div className="table-scroll">
                <table className="data-table">
                  <thead><tr><th>Application</th><th>Loan amount</th><th>Tenure</th><th>Monthly EMI</th><th>Status</th><th><span className="sr-only">Open</span></th></tr></thead>
                  <tbody>{loans.map((loan) => (
                    <tr key={loan.id}>
                      <td><Link to={`/loans/${loan.id}`} className="loan-id-link" data-testid={`loan-row-${loan.id}`}>Loan #{loan.id}<small>Applied {new Date(`${loan.applied_on}T00:00:00`).toLocaleDateString('en-IN')}</small></Link></td>
                      <td className="table-amount">{formatINR(loan.amount)}</td>
                      <td>{loan.tenure_months} months</td>
                      <td>{formatINR(loan.emi)}</td>
                      <td><StatusPill status={loan.status} /></td>
                      <td><Link className="table-arrow" to={`/loans/${loan.id}`} aria-label={`View loan ${loan.id}`}><MoveUpRight size={16} /></Link></td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            )}
          </section>

          <div className="dashboard-bottom">
            <div className="panel kyc-panel"><span className="metric-icon metric-green"><ShieldCheck size={18} /></span><div><h3>{profile?.kyc_status === 'verified' ? 'You’re all set' : 'One quick step to get started'}</h3><p>Mock KYC is a simulated profile check. No identity documents are collected.</p><Link className="subtle-link" to="/kyc">{profile?.kyc_status === 'verified' ? 'View verification' : 'Verify your profile'} <ArrowRight size={14} /></Link></div></div>
            <Link to="/eligibility" className="tip-card"><span className="tip-arrow"><MoveUpRight size={16} /></span><span className="eyebrow">A HELPFUL FIRST STEP</span><h3>Know your options</h3><p>Check how your preferred amount and term fit your profile.</p><span className="tip-cta">Check eligibility <ArrowRight size={15} /></span></Link>
          </div>
        </>
      )}
    </div>
  )
}
