import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { StatusBadge } from '../components/StatusBadge'
import { ApiError, reportsApi, type StrDraftDetail } from '../lib/api'
import { useAuth } from '../lib/auth'

function asStringList(value: unknown): string[] {
  if (!Array.isArray(value)) return []
  return value.map(String)
}

export function ReportDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [draft, setDraft] = useState<StrDraftDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [comments, setComments] = useState('')
  const [editReason, setEditReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [flash, setFlash] = useState<string | null>(null)

  const canDecide = user?.role === 'admin' || user?.role === 'fraud_analyst'

  async function load() {
    if (!id) return
    const data = await reportsApi.get(id)
    setDraft(data)
  }

  useEffect(() => {
    load().catch((err) => setError(String(err.message || err)))
  }, [id])

  async function runAction(
    action: 'approve' | 'reject' | 'escalate' | 'inconclusive' | 'reinvestigate' | 'edit',
  ) {
    if (!id || !draft) return
    setBusy(true)
    setFlash(null)
    try {
      let result: Record<string, unknown>
      if (action === 'approve') result = await reportsApi.approve(id, comments || undefined)
      else if (action === 'reject') result = await reportsApi.reject(id, comments || undefined)
      else if (action === 'escalate') result = await reportsApi.escalate(id, comments || undefined)
      else if (action === 'inconclusive') result = await reportsApi.inconclusive(id, comments || undefined)
      else if (action === 'reinvestigate') result = await reportsApi.reinvestigate(id, comments || undefined)
      else {
        const edits: Record<string, unknown> = {}
        if (editReason.trim()) edits.reason_for_suspicion = [editReason.trim()]
        result = await reportsApi.edit(id, edits, comments || undefined)
        const newId = (result.str_draft as { id?: string } | undefined)?.id
        if (newId) {
          navigate(`/reports/${newId}`, { replace: true })
          setFlash('Saved as a new draft version.')
          return
        }
      }
      setFlash(`Decision recorded: ${action.replaceAll('_', ' ')}.`)
      await load()
    } catch (err) {
      const detail =
        err instanceof ApiError
          ? typeof err.detail === 'object' && err.detail && 'message' in (err.detail as object)
            ? String((err.detail as { message: string }).message)
            : 'Action could not be completed.'
          : 'Action could not be completed.'
      setFlash(detail)
    } finally {
      setBusy(false)
    }
  }

  function onEdit(e: FormEvent) {
    e.preventDefault()
    void runAction('edit')
  }

  if (error) return <EmptyState title="STR draft not found" detail={error} />
  if (!draft) return <p className="text-sm text-[var(--muted)]">Loading draft…</p>

  const content = draft.report_content || {}
  const reasons = asStringList(content.reason_for_suspicion)
  const checklist = asStringList(content.analyst_checklist)
  const missing = asStringList(content.missing_information)
  const supporting = asStringList(content.supporting_evidence_ids)

  return (
    <div>
      <PageHeader
        title={`STR draft · version ${draft.report_version}`}
        subtitle="Preparation draft for analyst review. Not an automatic regulatory filing."
        actions={
          <Link to="/reports" className="btn btn-secondary">
            Back to drafts
          </Link>
        }
      />

      <div className="mb-5 flex flex-wrap gap-2">
        <StatusBadge value={draft.report_status} />
        <StatusBadge value={draft.filing_status} />
      </div>

      {flash ? (
        <p className="mb-5 rounded-lg border border-[var(--line)] bg-white px-4 py-3 text-sm text-[var(--navy)]">
          {flash}
        </p>
      ) : null}

      <div className="grid gap-4 xl:grid-cols-[1.35fr_0.9fr]">
        <div className="space-y-4">
          <section className="panel px-5 py-5">
            <h2 className="font-bold text-[var(--navy)]">Reason for suspicion</h2>
            <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm leading-relaxed">
              {reasons.length ? reasons.map((r) => <li key={r}>{r}</li>) : <li className="text-[var(--muted)]">None listed</li>}
            </ul>
          </section>

          <section className="panel px-5 py-5">
            <h2 className="font-bold text-[var(--navy)]">Analyst checklist</h2>
            <ul className="mt-3 space-y-2.5 text-sm">
              {checklist.length ? (
                checklist.map((item) => (
                  <li key={item} className="flex gap-3 rounded-lg bg-[#f8fafb] px-3 py-2.5">
                    <span className="mt-0.5 h-4 w-4 shrink-0 rounded border border-[var(--line-strong)] bg-white" />
                    <span>{item}</span>
                  </li>
                ))
              ) : (
                <li className="text-[var(--muted)]">No checklist items</li>
              )}
            </ul>
          </section>

          <section className="panel px-5 py-5">
            <h2 className="font-bold text-[var(--navy)]">Evidence & gaps</h2>
            <div className="mt-4 grid gap-4 md:grid-cols-2 text-sm">
              <div>
                <h3 className="text-xs font-bold uppercase tracking-[0.08em] text-[var(--muted)]">
                  Supporting evidence
                </h3>
                <ul className="mono mt-2 space-y-1 text-[12px]">
                  {supporting.length ? supporting.map((eid) => <li key={eid}>{eid}</li>) : <li>—</li>}
                </ul>
              </div>
              <div>
                <h3 className="text-xs font-bold uppercase tracking-[0.08em] text-[var(--muted)]">
                  Missing information
                </h3>
                <ul className="mt-2 space-y-1">
                  {missing.length ? missing.map((m) => <li key={m}>{m}</li>) : <li>—</li>}
                </ul>
              </div>
            </div>
            <p className="mt-4 text-sm">
              Risk assessment:{' '}
              <span className="font-semibold capitalize">
                {String(content.risk_assessment ?? '—')}
              </span>
            </p>
          </section>
        </div>

        <aside className="space-y-4">
          <section className="panel px-5 py-5">
            <h2 className="font-bold text-[var(--navy)]">Analyst decision</h2>
            <p className="mt-1 text-xs leading-relaxed text-[var(--muted)]">
              Record a disposition. External FMU filing remains a separate compliance process.
            </p>
            <label className="label mt-4">
              Comments
              <textarea
                className="field mt-1.5"
                rows={3}
                value={comments}
                onChange={(e) => setComments(e.target.value)}
                placeholder="Optional notes for the audit trail"
              />
            </label>

            <div className="mt-4 grid gap-2">
              <button
                type="button"
                disabled={busy || !canDecide || draft.report_status !== 'draft'}
                onClick={() => void runAction('approve')}
                className="btn btn-accent"
              >
                Approve draft
              </button>
              <button
                type="button"
                disabled={busy || !canDecide || draft.report_status === 'superseded'}
                onClick={() => void runAction('reject')}
                className="btn btn-danger"
              >
                Reject
              </button>
              <button
                type="button"
                disabled={busy || !canDecide}
                onClick={() => void runAction('escalate')}
                className="btn btn-warn"
              >
                Escalate
              </button>
              <button
                type="button"
                disabled={busy || !canDecide}
                onClick={() => void runAction('inconclusive')}
                className="btn btn-secondary"
              >
                Mark inconclusive
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void runAction('reinvestigate')}
                className="btn btn-secondary"
              >
                Request reinvestigation
              </button>
            </div>

            {!canDecide ? (
              <p className="mt-3 text-xs text-[var(--muted)]">
                Approve, reject, edit, and escalate require fraud analyst or admin access.
              </p>
            ) : null}
          </section>

          <form onSubmit={onEdit} className="panel px-5 py-5">
            <h2 className="font-bold text-[var(--navy)]">Edit draft</h2>
            <p className="mt-1 text-xs text-[var(--muted)]">
              Creates a new version and marks this one superseded.
            </p>
            <label className="label mt-3">
              Updated reason for suspicion
              <textarea
                className="field mt-1.5"
                rows={3}
                value={editReason}
                onChange={(e) => setEditReason(e.target.value)}
                placeholder="Evidence-grounded narrative"
              />
            </label>
            <button
              type="submit"
              disabled={busy || !canDecide || draft.report_status === 'approved'}
              className="btn btn-primary mt-3 w-full"
            >
              Save as new version
            </button>
          </form>

          <section className="panel px-5 py-5 text-sm">
            <h2 className="font-bold text-[var(--navy)]">Related case</h2>
            <Link className="link-accent mt-2 inline-block" to={`/investigations/${draft.investigation_id}`}>
              Open investigation
            </Link>
          </section>
        </aside>
      </div>
    </div>
  )
}
