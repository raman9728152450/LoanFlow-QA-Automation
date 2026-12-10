import { useEffect, useState } from 'react'
import { BadgeCheck, FileCheck2, LockKeyhole, ShieldCheck, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import { customerApi, getApiErrorMessage } from '../lib/api'
import type { CustomerProfile, KycResponse } from '../types/api'
import { InlineMessage, LoadingBlock, PageHeading, StatusPill } from '../components/ui'

export function KycPage() {
  const [profile, setProfile] = useState<CustomerProfile | null>(null)
  const [result, setResult] = useState<KycResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    customerApi.getProfile()
      .then(({ data }) => { if (active) setProfile(data) })
      .catch((requestError: unknown) => { if (active) setError(getApiErrorMessage(requestError)) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  async function verify() {
    setBusy(true)
    setError('')
    setResult(null)
    try {
      const { data } = await customerApi.verifyMockKyc()
      setResult(data)
      setProfile((current) => current ? { ...current, kyc_status: data.status } : current)
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page-stack">
      <PageHeading eyebrow="PROFILE CHECK" title="Mock KYC verification" description="A simple simulated check to confirm your profile is ready for eligibility review." />
      {loading ? <LoadingBlock label="Checking your verification status…" /> : profile && (
        <>
          <div className="kyc-banner"><div className="kyc-banner-icon"><ShieldCheck size={22} /></div><div><span className="eyebrow eyebrow-light">SIMULATED VERIFICATION ONLY</span><h2>No documents. No external checks.</h2><p>This demo checks your profile age using fictional profile details. It does not collect identity documents or contact a real KYC provider.</p></div><Sparkles className="kyc-sparkle" size={24} /></div>
          {error && <InlineMessage>{error}</InlineMessage>}
          {result && <InlineMessage tone={result.status === 'verified' ? 'success' : 'error'} testId="kyc-result">{result.message}</InlineMessage>}
          <section className="panel kyc-status-panel">
            <div className="kyc-status-copy"><span className={`kyc-large-icon ${profile.kyc_status === 'verified' ? 'kyc-complete' : ''}`}><BadgeCheck size={26} /></span><div><span className="eyebrow">CURRENT STATUS</span><h2><StatusPill status={profile.kyc_status} /></h2><p>{profile.kyc_status === 'verified' ? 'Your mock profile check is complete. You can continue to loan eligibility.' : 'Run the local mock check to confirm your profile meets the minimum age requirement.'}</p></div></div>
            <button type="button" className="button button-primary" onClick={verify} disabled={busy} data-testid="kyc-verify">
              {busy ? <><span className="spinner spinner-white" /> Verifying…</> : <><FileCheck2 size={17} /> {profile.kyc_status === 'verified' ? 'Run mock verification again' : 'Run mock verification'}</>}
            </button>
          </section>
          <div className="kyc-safety-note"><LockKeyhole size={16} /><span><b>Your privacy matters.</b> Only the profile fields already in your LoanFlow account are used. <Link to="/profile">Review your profile</Link>.</span></div>
        </>
      )}
    </div>
  )
}
