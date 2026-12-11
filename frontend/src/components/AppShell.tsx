import { useState } from 'react'
import {
  BadgeCheck,
  ChevronRight,
  CircleHelp,
  CreditCard,
  LayoutDashboard,
  LogOut,
  Menu,
  UserRound,
  WalletCards,
  X,
} from 'lucide-react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/context'

const navigation = [
  { to: '/dashboard', label: 'Overview', icon: LayoutDashboard },
  { to: '/apply', label: 'Apply for a loan', icon: WalletCards },
  { to: '/eligibility', label: 'Eligibility', icon: CreditCard },
  { to: '/profile', label: 'My profile', icon: UserRound },
  { to: '/kyc', label: 'Mock KYC', icon: BadgeCheck },
]

export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false)
  const [logoutBusy, setLogoutBusy] = useState(false)
  const { customer, logout } = useAuth()
  const navigate = useNavigate()

  async function signOut() {
    setLogoutBusy(true)
    try {
      await logout()
      navigate('/', { replace: true })
    } catch (error) {
      if (!(error instanceof Error)) throw error
      navigate('/login?reason=logout-unconfirmed', { replace: true })
    } finally {
      setLogoutBusy(false)
    }
  }

  return (
    <div className="workspace min-h-screen">
      {menuOpen && <button className="mobile-backdrop" onClick={() => setMenuOpen(false)} aria-label="Close navigation" />}
      <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
        <div className="sidebar-brand">
          <span className="brand-mark"><WalletCards size={21} /></span>
          <span>Loan<span className="brand-flow">Flow</span></span>
          <button className="icon-button mobile-close" onClick={() => setMenuOpen(false)} aria-label="Close navigation">
            <X size={19} />
          </button>
        </div>
        <div className="sidebar-caption">YOUR WORKSPACE</div>
        <nav className="side-nav" aria-label="Customer navigation">
          {navigation.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setMenuOpen(false)}
              className={({ isActive }) => `side-link ${isActive ? 'side-link-active' : ''}`}
              data-testid={`nav-${to.slice(1)}`}
            >
              <Icon size={18} strokeWidth={1.8} />
              <span>{label}</span>
              {to === '/dashboard' && <ChevronRight className="side-link-chevron" size={15} />}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="help-card">
            <span className="help-icon"><CircleHelp size={17} /></span>
            <p>Need a hand?</p>
            <span>We’re here to help you navigate your loan journey.</span>
            <a href="mailto:support@loanflow.example">Contact support <ChevronRight size={14} /></a>
          </div>
          <button className="side-link sign-out" onClick={signOut} disabled={logoutBusy} data-testid="logout-button">
            <LogOut size={18} /><span>Sign out</span>
          </button>
          <div className="sidebar-user">
            <div className="avatar">{customer?.email?.[0]?.toUpperCase() ?? 'L'}</div>
            <div className="sidebar-user-copy">
              <strong>{customer?.email ?? 'Customer'}</strong>
              <span>Personal account</span>
            </div>
          </div>
        </div>
      </aside>
      <main className="workspace-main">
        <header className="workspace-topbar">
          <button className="icon-button mobile-menu" onClick={() => setMenuOpen(true)} aria-label="Open navigation">
            <Menu size={21} />
          </button>
          <div className="topbar-crumb">Personal loan <span>/</span> <b>My account</b></div>
          <div className="topbar-actions">
            <span className="secure-pill"><span /> Secure session</span>
            <div className="topbar-avatar">{customer?.email?.[0]?.toUpperCase() ?? 'L'}</div>
          </div>
        </header>
        <div className="workspace-content"><Outlet /></div>
      </main>
    </div>
  )
}
