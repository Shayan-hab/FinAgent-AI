import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { ApiError } from '../lib/api'
import { useAuth } from '../lib/auth'

export function LoginPage() {
  const { user, loading, login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('analyst@example.com')
  const [password, setPassword] = useState('ChangeMeAnalyst123!')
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
      setError(err instanceof ApiError ? String(err.detail) : 'Login failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="relative flex min-h-screen items-center justify-center px-4 py-10">
      <div className="absolute inset-0 overflow-hidden">
        <div className="absolute -left-20 top-10 h-72 w-72 rounded-full bg-[rgba(26,107,106,0.2)] blur-3xl" />
        <div className="absolute bottom-0 right-0 h-80 w-80 rounded-full bg-[rgba(196,123,45,0.18)] blur-3xl" />
      </div>

      <div className="relative w-full max-w-md">
        <p className="brand-mark text-center text-4xl font-semibold tracking-tight text-[var(--ink)]">
          FinAgent-AI
        </p>
        <p className="mt-2 text-center text-sm text-[var(--muted)]">
          Pakistan-calibrated fraud investigation. STR drafts only — never auto-filed with FMU.
        </p>

        <form onSubmit={onSubmit} className="surface mt-8 px-6 py-7">
          <label className="block text-sm font-medium">
            Email
            <input
              className="mt-1.5 w-full border border-[var(--line)] bg-white/70 px-3 py-2 outline-none focus:border-[var(--teal)]"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="username"
              required
            />
          </label>
          <label className="mt-4 block text-sm font-medium">
            Password
            <input
              className="mt-1.5 w-full border border-[var(--line)] bg-white/70 px-3 py-2 outline-none focus:border-[var(--teal)]"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </label>
          {error ? (
            <p className="mt-3 text-sm text-[var(--danger)]">{error}</p>
          ) : null}
          <button
            type="submit"
            disabled={submitting}
            className="mt-6 w-full bg-[var(--ink)] px-4 py-2.5 text-sm font-medium text-[var(--sand)] transition hover:bg-[var(--ink-soft)] disabled:opacity-60"
          >
            {submitting ? 'Signing in…' : 'Sign in'}
          </button>
          <p className="mt-4 text-xs text-[var(--muted)]">
            Demo analyst: analyst@example.com / ChangeMeAnalyst123!
          </p>
        </form>
      </div>
    </div>
  )
}
