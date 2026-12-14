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
        subtitle="Filter by Pakistan payment channel (Raast, IBFT, ATM, branchless, and more)."
      />

      <div className="mb-4 flex flex-wrap items-center gap-3">
        <label className="text-sm text-[var(--muted)]">
          Channel
          <select
            className="ml-2 border border-[var(--line)] bg-white/70 px-3 py-2 text-[var(--ink)]"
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
        <p className="mono text-sm text-[var(--muted)]">{total} total</p>
      </div>

      {error ? <EmptyState title="Could not load transactions" detail={error} /> : null}
      {loading ? <p className="text-sm text-[var(--muted)]">Loading…</p> : null}
      {!loading && !error && items.length === 0 ? (
        <EmptyState
          title="No transactions yet"
          detail="Seed synthetic demo data or ingest a PKR transaction via the API."
        />
      ) : null}

      {items.length > 0 ? (
        <div className="surface overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="border-b border-[var(--line)] text-[var(--muted)]">
              <tr>
                <th className="px-4 py-3 font-medium">Reference</th>
                <th className="px-4 py-3 font-medium">Channel</th>
                <th className="px-4 py-3 font-medium">Amount (PKR)</th>
                <th className="px-4 py-3 font-medium">Risk</th>
                <th className="px-4 py-3 font-medium">When</th>
              </tr>
            </thead>
            <tbody>
              {items.map((t) => (
                <tr key={t.id} className="border-b border-[var(--line)] last:border-0">
                  <td className="px-4 py-3">
                    <Link className="font-medium text-[var(--teal)] hover:underline" to={`/transactions/${t.id}`}>
                      {t.transaction_reference}
                    </Link>
                    {t.is_synthetic ? (
                      <span className="ml-2 text-xs text-[var(--muted)]">synthetic</span>
                    ) : null}
                  </td>
                  <td className="px-4 py-3">{channelLabel(t.transaction_channel)}</td>
                  <td className="mono px-4 py-3">{t.amount_pkr}</td>
                  <td className="px-4 py-3">
                    <StatusBadge value={t.risk_category} />
                  </td>
                  <td className="mono px-4 py-3 text-[var(--muted)]">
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
