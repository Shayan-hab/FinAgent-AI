import { Link, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { useAuth } from './lib/auth'
import { DashboardPage } from './pages/Dashboard'
import { HelpPage } from './pages/Help'
import { InvestigationDetailPage } from './pages/InvestigationDetail'
import { InvestigationsPage } from './pages/Investigations'
import { LoginPage } from './pages/Login'
import { ReportDetailPage } from './pages/ReportDetail'
import { ReportsPage } from './pages/Reports'
import { TransactionDetailPage } from './pages/TransactionDetail'
import { TransactionsPage } from './pages/Transactions'

function Protected({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--paper)] text-sm text-[var(--muted)]">
        Loading FinAgent-AI…
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/help" element={<HelpPagePublic />} />
      <Route
        path="/"
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="transactions" element={<TransactionsPage />} />
        <Route path="transactions/:id" element={<TransactionDetailPage />} />
        <Route path="investigations" element={<InvestigationsPage />} />
        <Route path="investigations/:id" element={<InvestigationDetailPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="reports/:id" element={<ReportDetailPage />} />
        <Route path="guide" element={<HelpPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

function HelpPagePublic() {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-[var(--muted)]">
        Loading…
      </div>
    )
  }
  if (user) return <Navigate to="/guide" replace />
  return (
    <div className="min-h-screen bg-[var(--paper)]">
      <header className="border-b border-[var(--line)] bg-white px-4 py-4 lg:px-8">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-3">
          <p className="brand-mark text-xl font-extrabold text-[var(--navy)]">FinAgent-AI</p>
          <Link to="/login" className="btn btn-primary">
            Sign in
          </Link>
        </div>
      </header>
      <main className="px-4 py-8 lg:px-8">
        <HelpPage />
      </main>
    </div>
  )
}
