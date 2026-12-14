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
        subtitle="Open a case to review evidence, agent findings, and the analyst checklist."
        actions={
          <Link to="/guide" className="btn btn-secondary">
            How cases work
          </Link>
        }
      />

      <div className="mb-5">
        <select
          className="field !w-auto min-w-[220px]"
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

      {error ? <EmptyState title="Unable to load investigations" detail={error} /> : null}
      {loading ? <p className="text-sm text-[var(--muted)]">Loading cases…</p> : null}
      {!loading && !error && items.length === 0 ? (
        <EmptyState
          title="No cases in this filter"
          detail="Change the status filter, or wait for a high-risk payment to open an investigation."
        />
      ) : null}

      {items.length > 0 ? (
        <div className="table-wrap">
          <table className="data-table min-w-[780px]">
            <thead>
              <tr>
                <th>Case</th>
                <th>Initial score</th>
                <th>Status</th>
                <th>Risk level</th>
                <th>Opened</th>
              </tr>
            </thead>
            <tbody>
              {items.map((inv) => (
                <tr key={inv.id}>
                  <td>
                    <Link to={`/investigations/${inv.id}`} className="link-accent">
                      {inv.investigation_reference}
                    </Link>
                  </td>
                  <td className="mono font-medium">{inv.initial_risk_score}</td>
                  <td>
                    <StatusBadge value={inv.investigation_status} />
                  </td>
                  <td>
                    <StatusBadge value={inv.investigation_risk_level} />
                  </td>
                  <td className="mono text-[var(--muted)]">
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
