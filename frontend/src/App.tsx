import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import { AppShell } from './components/AppShell'
import { ProtectedRoute } from './components/ProtectedRoute'
import { ApplyPage } from './pages/ApplyPage'
import { KycPage } from './pages/KycPage'
import { DashboardPage } from './pages/DashboardPage'
import { EligibilityPage } from './pages/EligibilityPage'
import { LandingPage } from './pages/LandingPage'
import { LoanDetailPage } from './pages/LoanDetailPage'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import { ProfilePage } from './pages/ProfilePage'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route element={<ProtectedRoute />}>
            <Route element={<AppShell />}>
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/kyc" element={<KycPage />} />
              <Route path="/eligibility" element={<EligibilityPage />} />
              <Route path="/apply" element={<ApplyPage />} />
              <Route path="/loans/:loanId" element={<LoanDetailPage />} />
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
