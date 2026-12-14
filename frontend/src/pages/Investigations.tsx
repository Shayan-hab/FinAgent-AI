import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { StatusBadge } from '../components/StatusBadge'
import { investigationsApi, type InvestigationRow } from '../lib/api'

const STATUS_FILTERS = [
  { value: '', label: 'All statuses' },
  { value: 'awaiting_review', label: 'Awaiting review' },
  { value: 'running', label: 'Running' },
  { value: 'pending', label: 'Pending' },
  { value: 'reinvestigation', label: 'Reinvestigation' },
  { value: 'completed', label: 'Completed' },
]

export function InvestigationsPage() {
  const [status, setStatus] = useState('awaiting_review')
  const [items, setItems] = useState<InvestigationRow[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    investigationsApi
      .list({ status: status || undefined })
      .then((res) => {
        setItems(res.items)
        setError(null)
      })
      .catch((err) => setError(String(err.message || err)))
      .finally(() => setLoading(false))
  }, [status])

  return (
    <div>
      <PageHeader
        title="Investigations"
        subtitle="Open a case to walk the five analyst questions with agent evidence and STR drafts."
      />

      <div className="mb-4">
        <select
          className="border border-[var(--line)] bg-white/70 px-3 py-2 text-sm"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          {STATUS_FILTERS.map((s) => (
            <option key={s.value || 'all'} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>
      </div>

      {error ? <EmptyState title="Could not load investigations" detail={error} /> : null}
      {loading ? <p className="text-sm text-[var(--muted)]">Loading…</p> : null}
      {!loading && !error && items.length === 0 ? (
        <EmptyState
          title="No investigations in this filter"
          detail="Ingest a high-risk transaction or change the status filter."
        />
      ) : null}

      {items.length > 0 ? (
        <div className="surface overflow-x-auto">
          <table className="w-full min-w-[760px] text-left text-sm">
            <thead className="border-b border-[var(--line)] text-[var(--muted)]">
              <tr>
                <th className="px-4 py-3 font-medium">Reference</th>
                <th className="px-4 py-3 font-medium">Initial score</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Risk level</th>
                <th className="px-4 py-3 font-medium">Created</th>
              </tr>
            </thead>
            <tbody>
              {items.map((inv) => (
                <tr key={inv.id} className="border-b border-[var(--line)] last:border-0">
                  <td className="px-4 py-3">
                    <Link
                      to={`/investigations/${inv.id}`}
                      className="font-medium text-[var(--teal)] hover:underline"
                    >
                      {inv.investigation_reference}
                    </Link>
                  </td>
                  <td className="mono px-4 py-3">{inv.initial_risk_score}</td>
                  <td className="px-4 py-3">
                    <StatusBadge value={inv.investigation_status} />
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={inv.investigation_risk_level} />
                  </td>
                  <td className="mono px-4 py-3 text-[var(--muted)]">
                    {new Date(inv.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
