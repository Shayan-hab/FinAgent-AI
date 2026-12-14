import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { ApiError } from '../lib/api'
import { useAuth } from '../lib/auth'

export function LoginPage() {
  const { user, loading, login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  if (!loading && user) return <Navigate to="/" replace />

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      await login(email, password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err instanceof ApiError ? 'Invalid email or password.' : 'Unable to sign in right now.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.05fr_0.95fr]">
      <section className="relative hidden overflow-hidden bg-[var(--navy)] text-[#eef4f7] lg:flex lg:flex-col lg:justify-between lg:px-12 lg:py-12">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_15%_20%,rgba(14,124,102,0.35),transparent_45%),radial-gradient(circle_at_85%_80%,rgba(29,69,88,0.55),transparent_40%)]" />
        <div className="relative">
          <p className="brand-mark text-4xl font-extrabold tracking-tight">FinAgent-AI</p>
          <p className="mt-3 max-w-md text-sm leading-relaxed text-[rgba(238,244,247,0.7)]">
            Enterprise fraud investigation for Pakistani digital payments — Raast, IBFT, ATM, and more.
          </p>
        </div>
        <div className="relative max-w-lg">
          <h1 className="brand-mark text-4xl font-extrabold leading-tight tracking-tight xl:text-5xl">
            Investigate with evidence. Decide with confidence.
          </h1>
          <p className="mt-5 text-[0.95rem] leading-relaxed text-[rgba(238,244,247,0.72)]">
            Score payments, run specialist agents, review STR preparation drafts, and keep every
            compliance decision under human control.
          </p>
        </div>
        <p className="relative text-xs text-[rgba(238,244,247,0.45)]">
          Secure analyst access · Draft STR workflow · No automatic regulatory filing
        </p>
      </section>

      <section className="flex items-center justify-center px-4 py-10">
        <div className="w-full max-w-[420px] animate-in">
          <div className="mb-8 lg:hidden">
            <p className="brand-mark text-3xl font-extrabold text-[var(--navy)]">FinAgent-AI</p>
            <p className="mt-2 text-sm text-[var(--muted)]">Fraud investigation workbench</p>
          </div>

          <div className="panel px-6 py-7 sm:px-8">
            <h2 className="text-xl font-bold text-[var(--navy)]">Sign in</h2>
            <p className="mt-1 text-sm text-[var(--muted)]">
              Use your bank-issued analyst credentials.
            </p>

            <form onSubmit={onSubmit} className="mt-6 space-y-4">
              <label className="label">
                Work email
                <input
                  className="field mt-1.5"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  autoComplete="username"
                  placeholder="you@bank.example"
                  required
                />
              </label>
              <label className="label">
                Password
                <input
                  className="field mt-1.5"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
                  required
                />
              </label>
              {error ? <p className="text-sm text-[var(--danger)]">{error}</p> : null}
              <button type="submit" disabled={submitting} className="btn btn-primary w-full py-3">
                {submitting ? 'Signing in…' : 'Continue'}
              </button>
            </form>
          </div>

          <p className="mt-5 text-center text-sm text-[var(--muted)]">
            New here?{' '}
            <Link to="/help" className="link-accent">
              Read the product guide
            </Link>{' '}
            before signing in.
          </p>
        </div>
      </section>
    </div>
  )
}
