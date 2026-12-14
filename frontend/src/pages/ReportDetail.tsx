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
          return
        }
      }
      setFlash(`Action ${action} applied. Filing status: ${String(result.filing_status ?? 'not_submitted')}`)
      await load()
    } catch (err) {
      const detail = err instanceof ApiError ? JSON.stringify(err.detail) : String(err)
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
  if (!draft) return <p className="text-sm text-[var(--muted)]">Loading…</p>

  const content = draft.report_content || {}
  const reasons = asStringList(content.reason_for_suspicion)
  const checklist = asStringList(content.analyst_checklist)
  const missing = asStringList(content.missing_information)
  const supporting = asStringList(content.supporting_evidence_ids)

  return (
    <div>
      <PageHeader
        title={`STR draft v${draft.report_version}`}
        subtitle={draft.disclaimer}
        actions={
          <Link to="/reports" className="text-sm text-[var(--teal)] hover:underline">
            Back to STR list
          </Link>
        }
      />

      <div className="mb-4 flex flex-wrap gap-2">
        <StatusBadge value={draft.report_status} />
        <StatusBadge value={draft.filing_status} />
        <span className="mono text-sm text-[var(--muted)]">{draft.template_id}</span>
      </div>

      {flash ? (
        <p className="mb-4 border border-[var(--line)] bg-white/60 px-3 py-2 text-sm text-[var(--ink-soft)]">
          {flash}
        </p>
      ) : null}

      <div className="grid gap-4 xl:grid-cols-[1.4fr_1fr]">
        <div className="space-y-4">
          <section className="surface px-5 py-4">
            <h2 className="font-semibold">Reason for suspicion</h2>
            <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">
              {reasons.length ? reasons.map((r) => <li key={r}>{r}</li>) : <li className="text-[var(--muted)]">None</li>}
            </ul>
          </section>

          <section className="surface px-5 py-4">
            <h2 className="font-semibold">Analyst checklist</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {checklist.length ? (
                checklist.map((item) => (
                  <li key={item} className="flex gap-2">
                    <span className="text-[var(--teal)]">☐</span>
                    <span>{item}</span>
                  </li>
                ))
              ) : (
                <li className="text-[var(--muted)]">None</li>
              )}
            </ul>
          </section>

          <section className="surface px-5 py-4">
            <h2 className="font-semibold">Evidence & gaps</h2>
            <div className="mt-3 grid gap-4 md:grid-cols-2 text-sm">
              <div>
                <h3 className="text-[var(--muted)]">Supporting evidence IDs</h3>
                <ul className="mono mt-2 space-y-1">
                  {supporting.length ? supporting.map((id) => <li key={id}>{id}</li>) : <li>—</li>}
                </ul>
              </div>
              <div>
                <h3 className="text-[var(--muted)]">Missing information</h3>
                <ul className="mt-2 space-y-1">
                  {missing.length ? missing.map((m) => <li key={m}>{m}</li>) : <li>—</li>}
                </ul>
              </div>
            </div>
            <p className="mt-4 text-sm">
              Risk assessment:{' '}
              <span className="font-medium">{String(content.risk_assessment ?? '—')}</span>
            </p>
          </section>

          {draft.report_markdown ? (
            <section className="surface px-5 py-4">
              <h2 className="font-semibold">Markdown export preview</h2>
              <pre className="mono mt-3 max-h-80 overflow-auto whitespace-pre-wrap text-xs text-[var(--muted)]">
                {draft.report_markdown}
              </pre>
            </section>
          ) : null}
        </div>

        <aside className="space-y-4">
          <section className="surface px-5 py-4">
            <h2 className="font-semibold">HITL actions</h2>
            <p className="mt-1 text-xs text-[var(--muted)]">
              Even after approve, filing_status remains not_submitted. No FMU submit endpoint exists.
            </p>
            <label className="mt-4 block text-sm">
              Comments
              <textarea
                className="mt-1.5 w-full border border-[var(--line)] bg-white/70 px-3 py-2 text-sm"
                rows={3}
                value={comments}
                onChange={(e) => setComments(e.target.value)}
                placeholder="Optional analyst notes"
              />
            </label>

            <div className="mt-4 grid gap-2">
              <button
                type="button"
                disabled={busy || !canDecide || draft.report_status !== 'draft'}
                onClick={() => void runAction('approve')}
                className="bg-[var(--ok)] px-3 py-2 text-sm font-medium text-white disabled:opacity-50"
              >
                Approve draft
              </button>
              <button
                type="button"
                disabled={busy || !canDecide || draft.report_status === 'superseded'}
                onClick={() => void runAction('reject')}
                className="bg-[var(--danger)] px-3 py-2 text-sm font-medium text-white disabled:opacity-50"
              >
                Reject
              </button>
              <button
                type="button"
                disabled={busy || !canDecide}
                onClick={() => void runAction('escalate')}
                className="bg-[var(--signal)] px-3 py-2 text-sm font-medium text-white disabled:opacity-50"
              >
                Escalate
              </button>
              <button
                type="button"
                disabled={busy || !canDecide}
                onClick={() => void runAction('inconclusive')}
                className="border border-[var(--line)] bg-white/70 px-3 py-2 text-sm disabled:opacity-50"
              >
                Mark inconclusive
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void runAction('reinvestigate')}
                className="border border-[var(--ink)] px-3 py-2 text-sm font-medium disabled:opacity-50"
              >
                Request reinvestigation
              </button>
            </div>

            {!canDecide ? (
              <p className="mt-3 text-xs text-[var(--muted)]">
                Approve/reject/edit/escalate require fraud_analyst or admin. You can still request reinvestigation.
              </p>
            ) : null}
          </section>

          <form onSubmit={onEdit} className="surface px-5 py-4">
            <h2 className="font-semibold">Edit → new version</h2>
            <p className="mt-1 text-xs text-[var(--muted)]">
              Supersedes this draft and creates the next report_version.
            </p>
            <label className="mt-3 block text-sm">
              Replacement reason for suspicion
              <textarea
                className="mt-1.5 w-full border border-[var(--line)] bg-white/70 px-3 py-2 text-sm"
                rows={3}
                value={editReason}
                onChange={(e) => setEditReason(e.target.value)}
                placeholder="Edited narrative grounded on evidence"
              />
            </label>
            <button
              type="submit"
              disabled={busy || !canDecide || draft.report_status === 'approved'}
              className="mt-3 w-full bg-[var(--ink)] px-3 py-2 text-sm font-medium text-[var(--sand)] disabled:opacity-50"
            >
              Save edit as new draft
            </button>
          </form>

          <section className="surface px-5 py-4 text-sm">
            <h2 className="font-semibold">Links</h2>
            <ul className="mt-2 space-y-2">
              <li>
                <Link
                  className="text-[var(--teal)] hover:underline"
                  to={`/investigations/${draft.investigation_id}`}
                >
                  Open investigation (five questions)
                </Link>
              </li>
            </ul>
          </section>
        </aside>
      </div>
    </div>
  )
}
