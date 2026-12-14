import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { StatusBadge } from '../components/StatusBadge'
import { transactionsApi, type TransactionDetail } from '../lib/api'
import { channelLabel } from '../lib/channels'

export function TransactionDetailPage() {
  const { id } = useParams()
  const [txn, setTxn] = useState<TransactionDetail | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    transactionsApi
      .get(id)
      .then(setTxn)
      .catch((err) => setError(String(err.message || err)))
  }, [id])

  if (error) return <EmptyState title="Transaction not found" detail={error} />
  if (!txn) return <p className="text-sm text-[var(--muted)]">Loading…</p>

  const prediction = txn.prediction as Record<string, unknown> | null | undefined

  return (
    <div>
      <PageHeader
        title={txn.transaction_reference}
        subtitle={`${channelLabel(txn.transaction_channel)} · ${txn.currency}`}
        actions={
          <Link to="/transactions" className="text-sm text-[var(--teal)] hover:underline">
            Back to list
          </Link>
        }
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="surface px-5 py-4">
          <h2 className="font-semibold">Transaction</h2>
          <dl className="mt-3 space-y-2 text-sm">
            <div className="flex justify-between gap-4">
              <dt className="text-[var(--muted)]">Amount PKR</dt>
              <dd className="mono">{txn.amount_pkr}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-[var(--muted)]">Rail</dt>
              <dd>{txn.payment_rail}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-[var(--muted)]">Risk</dt>
              <dd>
                <StatusBadge value={txn.risk_category} />
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-[var(--muted)]">IP</dt>
              <dd className="mono">{txn.source_ip || '—'}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-[var(--muted)]">Device</dt>
              <dd className="mono text-right">{txn.device_fingerprint || '—'}</dd>
            </div>
          </dl>
        </section>

        <section className="surface px-5 py-4">
          <h2 className="font-semibold">ML prediction</h2>
          {prediction ? (
            <dl className="mt-3 space-y-2 text-sm">
              {Object.entries(prediction)
                .filter(([k]) => !['top_features', 'shap_values'].includes(k))
                .slice(0, 8)
                .map(([k, v]) => (
                  <div key={k} className="flex justify-between gap-4">
                    <dt className="text-[var(--muted)]">{k}</dt>
                    <dd className="mono text-right">{typeof v === 'object' ? JSON.stringify(v) : String(v)}</dd>
                  </div>
                ))}
            </dl>
          ) : (
            <p className="mt-3 text-sm text-[var(--muted)]">No prediction attached.</p>
          )}
        </section>
      </div>
    </div>
  )
}
