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
    { key: 'total_transactions', label: 'Transactions monitored', hint: 'All scored payments' },
    { key: 'suspicious_transactions', label: 'Elevated risk payments', hint: 'High / critical' },
    { key: 'open_investigations', label: 'Open investigations', hint: 'Needs analyst attention' },
    { key: 'pending_analyst_approvals', label: 'STR drafts in review', hint: 'Awaiting decision' },
  ]

  return (
    <div>
      <PageHeader
        title="Operations overview"
        subtitle="Live fraud operations snapshot for Pakistan digital payments."
        actions={
          <>
            <Link to="/investigations" className="btn btn-secondary">
              View cases
            </Link>
            <Link to="/reports" className="btn btn-primary">
              Review STR drafts
            </Link>
          </>
        }
      />

      {error ? <EmptyState title="Dashboard unavailable" detail={error} /> : null}
      {!error && !data ? <p className="text-sm text-[var(--muted)]">Loading overview…</p> : null}

      {data ? (
        <div className="stagger grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {metrics.map((m) => (
            <div key={m.key} className="panel px-5 py-5">
              <p className="text-xs font-bold uppercase tracking-[0.08em] text-[var(--muted)]">
                {m.label}
              </p>
              <p className="mono mt-3 text-3xl font-bold tracking-tight text-[var(--navy)]">
                {String(data[m.key] ?? '—')}
              </p>
              <p className="mt-2 text-xs text-[var(--muted)]">{m.hint}</p>
            </div>
          ))}
        </div>
      ) : null}

      <div className="mt-5 grid gap-4 lg:grid-cols-[1.2fr_0.8fr]">
        <section className="panel px-6 py-5">
          <h2 className="text-base font-bold text-[var(--navy)]">Recommended next steps</h2>
          <ul className="mt-4 space-y-3 text-sm">
            <li className="flex items-start justify-between gap-3 border-b border-[var(--line)] pb-3">
              <div>
                <p className="font-semibold text-[var(--text)]">Clear STR drafts awaiting review</p>
                <p className="mt-0.5 text-[var(--muted)]">Approve, reject, or request more investigation.</p>
              </div>
              <Link to="/reports" className="link-accent shrink-0">
                Open
              </Link>
            </li>
            <li className="flex items-start justify-between gap-3 border-b border-[var(--line)] pb-3">
              <div>
                <p className="font-semibold text-[var(--text)]">Work open investigations</p>
                <p className="mt-0.5 text-[var(--muted)]">Run agents and review the five case questions.</p>
              </div>
              <Link to="/investigations" className="link-accent shrink-0">
                Open
              </Link>
            </li>
            <li className="flex items-start justify-between gap-3">
              <div>
                <p className="font-semibold text-[var(--text)]">Scan channel activity</p>
                <p className="mt-0.5 text-[var(--muted)]">Filter Raast, IBFT, ATM, or branchless payments.</p>
              </div>
              <Link to="/transactions" className="link-accent shrink-0">
                Open
              </Link>
            </li>
          </ul>
        </section>

        <section className="panel bg-[linear-gradient(160deg,#0b1f2a_0%,#143344_55%,#0e7c66_140%)] px-6 py-5 text-[#eef4f7]">
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-[rgba(238,244,247,0.55)]">
            New analyst?
          </p>
          <h2 className="mt-2 text-xl font-extrabold tracking-tight">Start with the product guide</h2>
          <p className="mt-3 text-sm leading-relaxed text-[rgba(238,244,247,0.72)]">
            Learn what problem FinAgent-AI solves, how investigations work, and what each tab is for.
          </p>
          <Link
            to="/guide"
            className="btn mt-5 !border-0 !bg-white !text-[var(--navy)] hover:!bg-[#f3f7f8]"
          >
            Open Help
          </Link>
        </section>
      </div>
    </div>
  )
}
