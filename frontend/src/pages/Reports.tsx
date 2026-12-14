import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { StatusBadge } from '../components/StatusBadge'
import { reportsApi, type StrDraftRow } from '../lib/api'

export function ReportsPage() {
  const [status, setStatus] = useState('draft')
  const [items, setItems] = useState<StrDraftRow[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    reportsApi
      .list({ report_status: status || undefined })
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
        title="STR Review"
        subtitle="Suspicious Transaction Report preparation drafts for human decisioning."
        actions={
          <Link to="/guide" className="btn btn-secondary">
            STR workflow guide
          </Link>
        }
      />

      <div className="mb-5 flex flex-wrap items-center gap-3">
        <select
          className="field !w-auto min-w-[180px]"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          <option value="draft">Draft</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
          <option value="superseded">Superseded</option>
          <option value="">All</option>
        </select>
        <p className="text-sm text-[var(--muted)]">
          Drafts stay internal until your compliance process files externally.
        </p>
      </div>

      {error ? <EmptyState title="Unable to load STR drafts" detail={error} /> : null}
      {loading ? <p className="text-sm text-[var(--muted)]">Loading drafts…</p> : null}
      {!loading && !error && items.length === 0 ? (
        <EmptyState
          title="No drafts in this filter"
          detail="Run an investigation to generate an STR preparation draft."
        />
      ) : null}

      {items.length > 0 ? (
        <div className="table-wrap">
          <table className="data-table min-w-[760px]">
            <thead>
              <tr>
                <th>Draft</th>
                <th>Version</th>
                <th>Status</th>
                <th>Filing</th>
                <th>Generated</th>
              </tr>
            </thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.id}>
                  <td>
                    <Link to={`/reports/${r.id}`} className="link-accent">
                      Review draft
                    </Link>
                    <div className="mt-1">
                      <Link
                        to={`/investigations/${r.investigation_id}`}
                        className="text-xs text-[var(--muted)] hover:underline"
                      >
                        Linked investigation
                      </Link>
                    </div>
                  </td>
                  <td className="mono font-medium">v{r.report_version}</td>
                  <td>
                    <StatusBadge value={r.report_status} />
                  </td>
                  <td>
                    <StatusBadge value={r.filing_status} />
                  </td>
                  <td className="mono text-[var(--muted)]">
                    {new Date(r.generated_at).toLocaleString()}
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
