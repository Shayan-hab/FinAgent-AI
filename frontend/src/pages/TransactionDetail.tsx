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

  if (error) return <EmptyState title="Payment not found" detail={error} />
  if (!txn) return <p className="text-sm text-[var(--muted)]">Loading payment…</p>

  const prediction = txn.prediction as Record<string, unknown> | null | undefined
  const simplePred = prediction
    ? Object.entries(prediction).filter(([k]) =>
        ['risk_score', 'fraud_probability', 'risk_category', 'model_artifact', 'dataset_id'].includes(k),
      )
    : []

  return (
    <div>
      <PageHeader
        title={txn.transaction_reference}
        subtitle={`${channelLabel(txn.transaction_channel)} · ${txn.currency}`}
        actions={
          <Link to="/transactions" className="btn btn-secondary">
            Back to list
          </Link>
        }
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="panel px-5 py-5">
          <h2 className="text-sm font-bold uppercase tracking-[0.08em] text-[var(--muted)]">
            Payment details
          </h2>
          <dl className="mt-4 space-y-3 text-sm">
            {[
              ['Amount (PKR)', Number(txn.amount_pkr).toLocaleString()],
              ['Rail', txn.payment_rail],
              ['Type', txn.transaction_type],
              ['Source IP', txn.source_ip || '—'],
              ['Device', txn.device_fingerprint || '—'],
            ].map(([k, v]) => (
              <div key={k} className="flex items-center justify-between gap-4 border-b border-[var(--line)] pb-3 last:border-0">
                <dt className="text-[var(--muted)]">{k}</dt>
                <dd className="mono font-medium text-right">{v}</dd>
              </div>
            ))}
            <div className="flex items-center justify-between gap-4">
              <dt className="text-[var(--muted)]">Risk</dt>
              <dd>
                <StatusBadge value={txn.risk_category} />
              </dd>
            </div>
          </dl>
        </section>

        <section className="panel px-5 py-5">
          <h2 className="text-sm font-bold uppercase tracking-[0.08em] text-[var(--muted)]">
            Model signal
          </h2>
          {simplePred.length ? (
            <dl className="mt-4 space-y-3 text-sm">
              {simplePred.map(([k, v]) => (
                <div key={k} className="flex items-center justify-between gap-4 border-b border-[var(--line)] pb-3 last:border-0">
                  <dt className="capitalize text-[var(--muted)]">{k.replaceAll('_', ' ')}</dt>
                  <dd className="mono font-medium text-right">{String(v)}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <p className="mt-4 text-sm text-[var(--muted)]">No model prediction attached to this payment.</p>
          )}
        </section>
      </div>
    </div>
  )
}
