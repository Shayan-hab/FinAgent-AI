import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { StatusBadge } from '../components/StatusBadge'
import { transactionsApi, type TransactionRow } from '../lib/api'
import { PAKISTAN_CHANNELS, channelLabel } from '../lib/channels'

export function TransactionsPage() {
  const [channel, setChannel] = useState('')
  const [items, setItems] = useState<TransactionRow[]>([])
  const [total, setTotal] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    transactionsApi
      .list({ channel: channel || undefined })
      .then((res) => {
        setItems(res.items)
        setTotal(res.total)
        setError(null)
      })
      .catch((err) => setError(String(err.message || err)))
      .finally(() => setLoading(false))
  }, [channel])

  return (
    <div>
      <PageHeader
        title="Transactions"
        subtitle="Monitor payments across Pakistan rails and open any item for risk context."
      />

      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <label className="label flex items-center gap-2 !font-semibold">
          Channel
          <select
            className="field !w-auto min-w-[200px]"
            value={channel}
            onChange={(e) => setChannel(e.target.value)}
          >
            {PAKISTAN_CHANNELS.map((c) => (
              <option key={c.value || 'all'} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <p className="mono text-sm text-[var(--muted)]">{total.toLocaleString()} payments</p>
      </div>

      {error ? <EmptyState title="Unable to load transactions" detail={error} /> : null}
      {loading ? <p className="text-sm text-[var(--muted)]">Loading payments…</p> : null}
      {!loading && !error && items.length === 0 ? (
        <EmptyState
          title="No payments in this view"
          detail="Try another channel filter, or ingest / seed demo transactions from the backend."
        />
      ) : null}

      {items.length > 0 ? (
        <div className="table-wrap">
          <table className="data-table min-w-[760px]">
            <thead>
              <tr>
                <th>Reference</th>
                <th>Channel</th>
                <th>Amount (PKR)</th>
                <th>Risk</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {items.map((t) => (
                <tr key={t.id}>
                  <td>
                    <Link className="link-accent" to={`/transactions/${t.id}`}>
                      {t.transaction_reference}
                    </Link>
                  </td>
                  <td>{channelLabel(t.transaction_channel)}</td>
                  <td className="mono font-medium">{Number(t.amount_pkr).toLocaleString()}</td>
                  <td>
                    <StatusBadge value={t.risk_category} />
                  </td>
                  <td className="mono text-[var(--muted)]">
                    {new Date(t.timestamp).toLocaleString()}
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
