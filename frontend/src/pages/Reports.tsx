import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { StatusBadge } from '../components/StatusBadge'
import { reportsApi, type StrDraftRow } from '../lib/api'

export function ReportsPage() {
  const [status, setStatus] = useState('draft')
  const [items, setItems] = useState<StrDraftRow[]>([])
  const [disclaimer, setDisclaimer] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    reportsApi
      .list({ report_status: status || undefined })
      .then((res) => {
        setItems(res.items)
        setDisclaimer(res.disclaimer)
        setError(null)
      })
      .catch((err) => setError(String(err.message || err)))
      .finally(() => setLoading(false))
  }, [status])

  return (
    <div>
      <PageHeader
        title="STR Review"
        subtitle="Pakistan STR preparation drafts — not SAR. Approve for internal disposition only; never auto-submitted to FMU."
      />

      <div className="mb-4 flex flex-wrap items-center gap-3">
        <select
          className="border border-[var(--line)] bg-white/70 px-3 py-2 text-sm"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          <option value="draft">Draft</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
          <option value="superseded">Superseded</option>
          <option value="">All</option>
        </select>
        {disclaimer ? <p className="text-xs text-[var(--muted)]">{disclaimer}</p> : null}
      </div>

      {error ? <EmptyState title="Could not load STR drafts" detail={error} /> : null}
      {loading ? <p className="text-sm text-[var(--muted)]">Loading…</p> : null}
      {!loading && !error && items.length === 0 ? (
        <EmptyState title="No STR drafts in this filter" detail="Run an investigation to generate a draft." />
      ) : null}

      {items.length > 0 ? (
        <div className="surface overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="border-b border-[var(--line)] text-[var(--muted)]">
              <tr>
                <th className="px-4 py-3 font-medium">Draft</th>
                <th className="px-4 py-3 font-medium">Version</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Filing</th>
                <th className="px-4 py-3 font-medium">Generated</th>
              </tr>
            </thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.id} className="border-b border-[var(--line)] last:border-0">
                  <td className="px-4 py-3">
                    <Link to={`/reports/${r.id}`} className="font-medium text-[var(--teal)] hover:underline">
                      {r.id.slice(0, 8)}…
                    </Link>
                    <div className="mt-1">
                      <Link
                        to={`/investigations/${r.investigation_id}`}
                        className="text-xs text-[var(--muted)] hover:underline"
                      >
                        Investigation {r.investigation_id.slice(0, 8)}…
                      </Link>
                    </div>
                  </td>
                  <td className="mono px-4 py-3">v{r.report_version}</td>
                  <td className="px-4 py-3">
                    <StatusBadge value={r.report_status} />
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={r.filing_status} />
                  </td>
                  <td className="mono px-4 py-3 text-[var(--muted)]">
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
