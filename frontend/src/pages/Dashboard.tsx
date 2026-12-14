import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { dashboardApi } from '../lib/api'

export function DashboardPage() {
  const [data, setData] = useState<Record<string, unknown> | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    dashboardApi
      .summary()
      .then(setData)
      .catch((err) => setError(String(err.message || err)))
  }, [])

  const metrics = [
    { key: 'total_transactions', label: 'Transactions' },
    { key: 'suspicious_transactions', label: 'High / critical risk txns' },
    { key: 'open_investigations', label: 'Open investigations' },
    { key: 'high_risk_investigations', label: 'High-risk investigations' },
    { key: 'pending_analyst_approvals', label: 'STR drafts awaiting review' },
    { key: 'completed_investigations', label: 'Completed investigations' },
  ]

  return (
    <div>
      <PageHeader
        title="Dashboard"
        subtitle="Live aggregates from Postgres — no hardcoded KPIs. Currency default PKR."
        actions={
          <Link
            to="/reports"
            className="bg-[var(--ink)] px-4 py-2 text-sm font-medium text-[var(--sand)] hover:bg-[var(--ink-soft)]"
          >
            Open STR review
          </Link>
        }
      />

      {error ? <EmptyState title="Could not load dashboard" detail={error} /> : null}

      {!error && !data ? (
        <p className="text-sm text-[var(--muted)]">Loading…</p>
      ) : null}

      {data ? (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {metrics.map((m) => (
            <div key={m.key} className="surface px-5 py-4">
              <p className="text-sm text-[var(--muted)]">{m.label}</p>
              <p className="mono mt-2 text-3xl font-medium text-[var(--ink)]">
                {String(data[m.key] ?? '—')}
              </p>
            </div>
          ))}
        </div>
      ) : null}

      <section className="surface mt-6 px-5 py-4">
        <h2 className="text-lg font-semibold">Five investigation questions</h2>
        <ol className="mt-3 space-y-2 text-sm text-[var(--muted)]">
          <li>1. Why did the ML model flag this transaction?</li>
          <li>2. What did the specialized agents discover?</li>
          <li>3. Which evidence supports or contradicts fraud?</li>
          <li>4. Why did the system reach this assessment?</li>
          <li>5. What should the analyst review before deciding?</li>
        </ol>
        <p className="mt-3 text-xs text-[var(--muted)]">
          Open an investigation to see answers grounded on evidence IDs and correlation rules.
        </p>
      </section>
    </div>
  )
}
