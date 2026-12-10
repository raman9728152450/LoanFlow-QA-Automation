import { useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, CalendarDays, CircleDollarSign, Info } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { getApiErrorMessage, loanApi } from '../lib/api'
import type { Loan, Repayment } from '../types/api'
import { InlineMessage, LoadingBlock, PageHeading, StatusPill } from '../components/ui'
import { formatINR } from '../lib/format'

export function LoanDetailPage() {
  const { loanId } = useParams()
  const id = Number(loanId)
  const validId = Number.isInteger(id) && id > 0
  const [loan, setLoan] = useState<Loan | null>(null)
  const [repayments, setRepayments] = useState<Repayment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [confirmCancel, setConfirmCancel] = useState(false)
  const [cancelling, setCancelling] = useState(false)
  const [cancelled, setCancelled] = useState(false)

  useEffect(() => {
    let active = true
    if (!validId) return
    Promise.all([loanApi.get(id), loanApi.repayments(id)])
      .then(([loanResponse, repaymentResponse]) => {
        if (!active) return
        setLoan(loanResponse.data)
        setRepayments(repaymentResponse.data)
      })
      .catch((requestError: unknown) => { if (active) setError(getApiErrorMessage(requestError)) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [id, validId])

  async function cancelLoan() {
    if (!loan || cancelling) return
    setCancelling(true)
    setError('')
    try {
      const { data } = await loanApi.cancel(loan.id)
      setLoan(data)
      setRepayments((current) => current.map((row) => ({ ...row, status: 'cancelled' })))
      setCancelled(true)
      setConfirmCancel(false)
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setCancelling(false)
    }
  }

  return (
    <div className="page-stack">
      <Link to="/dashboard" className="back-link detail-back"><ArrowLeft size={15} /> Back to your loans</Link>
      {loading && validId ? <LoadingBlock label="Loading loan details and repayment schedule…" /> : !validId || (error && !loan) ? <InlineMessage>{validId ? error : 'Loan application not found.'}</InlineMessage> : loan && (
        <>
          <PageHeading
            eyebrow={`APPLICATION #${loan.id}`}
            title="Your loan details"
            description={`Application submitted ${new Date(`${loan.applied_on}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}.`}
            action={loan.status === 'approved' && !confirmCancel ? <button className="button button-outline-danger" onClick={() => setConfirmCancel(true)} data-testid="cancel-loan">Cancel loan</button> : undefined}
          />
          {error && <InlineMessage>{error}</InlineMessage>}
          {cancelled && <InlineMessage tone="success" testId="loan-cancelled-message">Loan cancelled. Its repayment installments are also marked cancelled.</InlineMessage>}
          {confirmCancel && (
            <div className="cancel-confirm" role="alertdialog" aria-labelledby="cancel-title" data-testid="cancel-confirmation">
              <div><h3 id="cancel-title">Cancel this loan?</h3><p>This changes the loan status and marks every repayment installment cancelled. This action cannot be undone.</p></div>
              <div className="cancel-confirm-actions"><button className="button button-quiet" onClick={() => setConfirmCancel(false)} data-testid="cancel-dismiss">Keep loan</button><button className="button button-danger" onClick={cancelLoan} disabled={cancelling} data-testid="cancel-confirm">{cancelling ? 'Cancelling…' : 'Confirm cancellation'}</button></div>
            </div>
          )}
          <section className="loan-detail-hero">
            <div className="loan-detail-main"><span className="eyebrow eyebrow-light">LOAN AMOUNT</span><strong>{formatINR(loan.amount)}</strong><div><StatusPill status={loan.status} /><span className="loan-ref">LoanFlow · #{loan.id}</span></div></div>
            <div className="loan-detail-stats"><div><span>Monthly EMI</span><b>{formatINR(loan.emi)}</b></div><div><span>Loan term</span><b>{loan.tenure_months} months</b></div><div><span>Interest rate</span><b>{loan.annual_interest_rate}% p.a.</b></div></div>
          </section>

          <section className="panel detail-breakdown">
            <div className="panel-heading"><div><span className="eyebrow">LOAN SUMMARY</span><h2>A clear view of your repayment</h2></div><span className="panel-heading-icon"><CircleDollarSign size={19} /></span></div>
            <div className="breakdown-grid">
              <div><span>Principal amount</span><strong>{formatINR(loan.amount)}</strong></div>
              <div><span>Total interest</span><strong>{formatINR(loan.total_interest)}</strong></div>
              <div><span>Total repayment</span><strong>{formatINR(loan.total_payment)}</strong></div>
              <div><span>Application date</span><strong>{new Date(`${loan.applied_on}T00:00:00`).toLocaleDateString('en-IN')}</strong></div>
            </div>
          </section>

          <section className="panel schedule-panel">
            <div className="panel-heading"><div><span className="eyebrow">YOUR REPAYMENT PLAN</span><h2>Installment schedule</h2><p>{repayments.length} monthly installments, returned by the LoanFlow API.</p></div><span className="panel-heading-icon"><CalendarDays size={18} /></span></div>
            {repayments.length === 0 ? <div className="empty-schedule" data-testid="repayment-empty">No repayment schedule is available for this application.</div> : (
              <div className="table-scroll">
                <table className="data-table repayment-table">
                  <thead><tr><th>Installment</th><th>Due date</th><th>Principal</th><th>Interest</th><th>Total due</th><th>Status</th></tr></thead>
                  <tbody>{repayments.map((row) => <tr key={row.installment_number} data-testid={`repayment-row-${row.installment_number}`}>
                    <td><span className="installment-number">{String(row.installment_number).padStart(2, '0')}</span></td>
                    <td>{new Date(`${row.due_date}T00:00:00`).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}</td>
                    <td>{formatINR(row.principal_due)}</td><td>{formatINR(row.interest_due)}</td><td className="table-amount">{formatINR(row.total_due)}</td><td><StatusPill status={row.status} /></td>
                  </tr>)}</tbody>
                </table>
              </div>
            )}
          </section>
          <div className="detail-disclaimer"><Info size={15} /><span>This schedule is simulated for Phase 1. No payment is collected or scheduled.</span><Link to="/dashboard">Back to dashboard <ArrowRight size={14} /></Link></div>
        </>
      )}
    </div>
  )
}
