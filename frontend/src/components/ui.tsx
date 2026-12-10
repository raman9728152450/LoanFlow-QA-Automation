import { AlertCircle, CheckCircle2, LoaderCircle } from 'lucide-react'
import type { ReactNode } from 'react'

export function PageHeading({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow?: string
  title: string
  description?: string
  action?: ReactNode
}) {
  return (
    <div className="page-heading">
      <div>
        {eyebrow && <div className="eyebrow">{eyebrow}</div>}
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {action && <div className="heading-action">{action}</div>}
    </div>
  )
}

export function InlineMessage({
  children,
  tone = 'error',
  testId = 'form-message',
}: {
  children: ReactNode
  tone?: 'error' | 'success' | 'info'
  testId?: string
}) {
  const Icon = tone === 'success' ? CheckCircle2 : AlertCircle
  return (
    <div className={`inline-message message-${tone}`} role={tone === 'error' ? 'alert' : 'status'} data-testid={testId}>
      <Icon size={18} />
      <span>{children}</span>
    </div>
  )
}

export function LoadingBlock({ label = 'Loading your information…' }: { label?: string }) {
  return (
    <div className="loading-block" role="status" data-testid="loading-state">
      <LoaderCircle className="spinner" size={22} />
      <span>{label}</span>
    </div>
  )
}

export function StatusPill({ status }: { status: string }) {
  const normalized = status.toLowerCase()
  const tone = normalized === 'approved' || normalized === 'verified' || normalized === 'paid'
    ? 'good'
    : normalized === 'cancelled' || normalized === 'rejected'
      ? 'muted'
      : 'pending'
  return <span className={`status-pill status-${tone}`} data-testid="loan-status">{status}</span>
}

export function Field({
  label,
  id,
  hint,
  children,
}: {
  label: string
  id: string
  hint?: string
  children: ReactNode
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children}
      {hint && <small>{hint}</small>}
    </div>
  )
}
