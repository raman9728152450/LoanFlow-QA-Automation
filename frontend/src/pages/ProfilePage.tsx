import { useEffect, useState, type FormEvent } from 'react'
import { Check, Save, UserRound } from 'lucide-react'
import { customerApi, getApiErrorMessage } from '../lib/api'
import { MAX_DATE_INPUT } from '../lib/format'
import type { CustomerProfile } from '../types/api'
import { Field, InlineMessage, LoadingBlock, PageHeading } from '../components/ui'

export function ProfilePage() {
  const [profile, setProfile] = useState<CustomerProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    let active = true
    customerApi.getProfile()
      .then(({ data }) => { if (active) setProfile(data) })
      .catch((requestError: unknown) => { if (active) setError(getApiErrorMessage(requestError)) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!profile) return
    setBusy(true)
    setError('')
    setSaved(false)
    const form = new FormData(event.currentTarget)
    const changes = {
      full_name: String(form.get('full_name')).trim(),
      date_of_birth: String(form.get('date_of_birth')),
      phone: String(form.get('phone')).trim(),
      address: String(form.get('address')).trim(),
      monthly_income: String(form.get('monthly_income')),
    }
    try {
      const { data } = await customerApi.updateProfile(changes)
      setProfile(data)
      setSaved(true)
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page-stack">
      <PageHeading eyebrow="ACCOUNT SETTINGS" title="Your profile" description="Keep your details up to date. Only fields supported by your LoanFlow account are shown." />
      {loading ? <LoadingBlock label="Loading your profile…" /> : profile && (
        <div className="profile-layout">
          <section className="panel profile-form-panel">
            <div className="panel-heading profile-heading"><div className="profile-icon"><UserRound size={20} /></div><div><h2>Personal information</h2><p>This information is stored on your account.</p></div></div>
            {error && <InlineMessage>{error}</InlineMessage>}
            {saved && <InlineMessage tone="success" testId="profile-success"><Check size={16} /> Your profile was updated successfully.</InlineMessage>}
            <form className="form-stack" onSubmit={submit} data-testid="profile-form">
              <Field label="Full name" id="profile-name"><input id="profile-name" name="full_name" required minLength={2} maxLength={150} defaultValue={profile.full_name} autoComplete="name" data-testid="profile-name" /></Field>
              <div className="form-grid">
                <Field label="Date of birth" id="profile-dob"><input id="profile-dob" name="date_of_birth" type="date" required max={MAX_DATE_INPUT} defaultValue={profile.date_of_birth} data-testid="profile-dob" /></Field>
                <Field label="Phone number" id="profile-phone"><input id="profile-phone" name="phone" type="tel" required pattern="^\+?[0-9][0-9\- ]{7,18}$" defaultValue={profile.phone} autoComplete="tel" data-testid="profile-phone" /></Field>
              </div>
              <Field label="Address" id="profile-address"><input id="profile-address" name="address" required minLength={5} maxLength={500} defaultValue={profile.address} autoComplete="street-address" data-testid="profile-address" /></Field>
              <Field label="Monthly income (₹)" id="profile-income"><input id="profile-income" name="monthly_income" type="number" min="0.01" step="0.01" required defaultValue={profile.monthly_income} data-testid="profile-income" /></Field>
              <div className="profile-form-foot"><span>Updating identity details resets mock KYC to pending.</span><button className="button button-primary" type="submit" disabled={busy} data-testid="profile-save">{busy ? <><span className="spinner spinner-white" /> Saving…</> : <><Save size={16} /> Save changes</>}</button></div>
            </form>
          </section>
          <aside className="profile-side-card">
            <span className="profile-side-icon"><UserRound size={19} /></span><span className="eyebrow">ACCOUNT DETAILS</span>
            <h3>{profile.full_name}</h3>
            <div className="profile-detail"><span>Customer ID</span><strong>#{profile.customer_id}</strong></div>
            <div className="profile-detail"><span>Mock KYC status</span><strong className="capitalize">{profile.kyc_status}</strong></div>
            <p>Your profile is only visible to your authenticated account.</p>
          </aside>
        </div>
      )}
    </div>
  )
}
