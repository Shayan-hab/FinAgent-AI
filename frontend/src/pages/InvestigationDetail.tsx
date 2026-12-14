import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { StatusBadge } from '../components/StatusBadge'
import {
  investigationsApi,
  reportsApi,
  type AgentLog,
  type EvidenceRow,
  type InvestigationDetail,
  type StrDraftRow,
} from '../lib/api'

const QUESTIONS = [
  {
    key: 'ml',
    title: '1. Why did ML flag this?',
    hint: 'Initial risk score, model artifact, and prediction features from the linked transaction.',
  },
  {
    key: 'agents',
    title: '2. What did agents discover?',
    hint: 'Customer, IP, device, and transaction/auth agent findings.',
  },
  {
    key: 'evidence',
    title: '3. What supports or contradicts?',
    hint: 'Evidence rows with verification_status suspicious vs confirmed.',
  },
  {
    key: 'assessment',
    title: '4. Why this assessment?',
    hint: 'Correlation risk level and rule indicators from the fraud correlation agent.',
  },
  {
    key: 'review',
    title: '5. What should the analyst review?',
    hint: 'STR draft checklist, missing evidence, and HITL actions.',
  },
]

export function InvestigationDetailPage() {
  const { id } = useParams()
  const [inv, setInv] = useState<InvestigationDetail | null>(null)
  const [agents, setAgents] = useState<AgentLog[]>([])
  const [evidence, setEvidence] = useState<EvidenceRow[]>([])
  const [drafts, setDrafts] = useState<StrDraftRow[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)

  const load = useCallback(async () => {
    if (!id) return
    const [detail, agentRes, evidenceRes, reportRes] = await Promise.all([
      investigationsApi.get(id),
      investigationsApi.agents(id),
      investigationsApi.evidence(id),
      reportsApi.list({ investigation_id: id }),
    ])
    setInv(detail)
    setAgents(agentRes.items)
    setEvidence(evidenceRes.items)
    setDrafts(reportRes.items)
  }, [id])

  useEffect(() => {
    load().catch((err) => setError(String(err.message || err)))
  }, [load])

  async function startInvestigation() {
    if (!id) return
    setBusy(true)
    setMessage(null)
    try {
      const result = await investigationsApi.start(id, 'sync')
      setMessage(`Orchestration: ${String(result.orchestration ?? 'langgraph')} → ${String(result.status)}`)
      await load()
    } catch (err) {
      setMessage(String((err as Error).message || err))
    } finally {
      setBusy(false)
    }
  }

  if (error) return <EmptyState title="Investigation not found" detail={error} />
  if (!inv) return <p className="text-sm text-[var(--muted)]">Loading…</p>

  const correlation = agents.find((a) => a.agent_name.includes('correlation'))
  const supporting = evidence.filter((e) => e.verification_status === 'suspicious')
  const confirming = evidence.filter((e) => e.verification_status === 'confirmed')
  const latestDraft = drafts[0]

  return (
    <div>
      <PageHeader
        title={inv.investigation_reference}
        subtitle={`Status ${inv.investigation_status.replaceAll('_', ' ')} · iteration ${inv.iteration_count}`}
        actions={
          <>
            <Link to="/investigations" className="text-sm text-[var(--teal)] hover:underline">
              Back
            </Link>
            <button
              type="button"
              disabled={busy}
              onClick={startInvestigation}
              className="bg-[var(--ink)] px-4 py-2 text-sm font-medium text-[var(--sand)] hover:bg-[var(--ink-soft)] disabled:opacity-60"
            >
              {busy ? 'Running…' : 'Start / re-run agents'}
            </button>
            {latestDraft ? (
              <Link
                to={`/reports/${latestDraft.id}`}
                className="border border-[var(--ink)] px-4 py-2 text-sm font-medium text-[var(--ink)] hover:bg-white/50"
              >
                Open STR draft v{latestDraft.report_version}
              </Link>
            ) : null}
          </>
        }
      />

      <div className="mb-4 flex flex-wrap gap-3 text-sm">
        <StatusBadge value={inv.investigation_status} />
        <StatusBadge value={inv.investigation_risk_level} />
        <span className="mono text-[var(--muted)]">score {inv.initial_risk_score}</span>
      </div>
      {message ? <p className="mb-4 text-sm text-[var(--teal)]">{message}</p> : null}

      <div className="space-y-4">
        {QUESTIONS.map((q) => (
          <section key={q.key} className="surface px-5 py-4">
            <h2 className="text-lg font-semibold">{q.title}</h2>
            <p className="mt-1 text-sm text-[var(--muted)]">{q.hint}</p>

            {q.key === 'ml' ? (
              <div className="mt-3 text-sm">
                <p>
                  Initial risk score: <span className="mono font-medium">{inv.initial_risk_score}</span>
                </p>
                <p className="mt-1 text-[var(--muted)]">
                  Linked transaction:{' '}
                  <Link className="text-[var(--teal)] hover:underline" to={`/transactions/${inv.transaction_id}`}>
                    {inv.transaction_id.slice(0, 8)}…
                  </Link>
                </p>
                <p className="mt-2 text-xs text-[var(--muted)]">
                  {inv.five_questions?.ml_explanation}
                </p>
              </div>
            ) : null}

            {q.key === 'agents' ? (
              <ul className="mt-3 space-y-3">
                {agents.length === 0 ? (
                  <li className="text-sm text-[var(--muted)]">No agent logs yet — start the investigation.</li>
                ) : (
                  agents.map((a) => (
                    <li key={`${a.agent_name}-${a.started_at}`} className="border-t border-[var(--line)] pt-3 first:border-0 first:pt-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium">{a.agent_name}</span>
                        <StatusBadge value={a.execution_status} />
                      </div>
                      <pre className="mono mt-2 overflow-x-auto whitespace-pre-wrap text-xs text-[var(--muted)]">
                        {JSON.stringify(a.output_summary, null, 2)}
                      </pre>
                    </li>
                  ))
                )}
              </ul>
            ) : null}

            {q.key === 'evidence' ? (
              <div className="mt-3 grid gap-4 md:grid-cols-2">
                <div>
                  <h3 className="text-sm font-medium text-[var(--signal)]">Supporting / suspicious</h3>
                  <ul className="mt-2 space-y-2 text-sm">
                    {supporting.length === 0 ? (
                      <li className="text-[var(--muted)]">None yet</li>
                    ) : (
                      supporting.slice(0, 8).map((e) => (
                        <li key={e.id}>
                          <span className="font-medium">{e.evidence_type}</span>
                          <span className="text-[var(--muted)]"> · {e.agent_name}</span>
                          <p className="text-xs text-[var(--muted)]">
                            {String((e.evidence_data as { summary?: string }).summary ?? e.evidence_source)}
                          </p>
                        </li>
                      ))
                    )}
                  </ul>
                </div>
                <div>
                  <h3 className="text-sm font-medium text-[var(--ok)]">Confirmed / contextual</h3>
                  <ul className="mt-2 space-y-2 text-sm">
                    {confirming.length === 0 ? (
                      <li className="text-[var(--muted)]">None yet</li>
                    ) : (
                      confirming.slice(0, 8).map((e) => (
                        <li key={e.id}>
                          <span className="font-medium">{e.evidence_type}</span>
                          <span className="text-[var(--muted)]"> · {e.agent_name}</span>
                        </li>
                      ))
                    )}
                  </ul>
                </div>
              </div>
            ) : null}

            {q.key === 'assessment' ? (
              <div className="mt-3 text-sm">
                <p>
                  Investigation risk:{' '}
                  <StatusBadge value={inv.investigation_risk_level} />
                </p>
                {correlation?.output_summary ? (
                  <pre className="mono mt-3 overflow-x-auto whitespace-pre-wrap text-xs text-[var(--muted)]">
                    {JSON.stringify(correlation.output_summary, null, 2)}
                  </pre>
                ) : (
                  <p className="mt-2 text-[var(--muted)]">Correlation output appears after agents run.</p>
                )}
              </div>
            ) : null}

            {q.key === 'review' ? (
              <div className="mt-3 text-sm">
                {latestDraft ? (
                  <>
                    <p>
                      Latest STR draft v{latestDraft.report_version}{' '}
                      <StatusBadge value={latestDraft.report_status} />{' '}
                      <StatusBadge value={latestDraft.filing_status} />
                    </p>
                    <p className="mt-2 text-[var(--muted)]">
                      Filing status stays <span className="mono">not_submitted</span> — FinAgent-AI never auto-files with FMU.
                    </p>
                    <Link
                      to={`/reports/${latestDraft.id}`}
                      className="mt-3 inline-block text-[var(--teal)] hover:underline"
                    >
                      Review STR draft →
                    </Link>
                  </>
                ) : (
                  <p className="text-[var(--muted)]">
                    No STR draft yet. Start the investigation to generate a preparation draft.
                  </p>
                )}
              </div>
            ) : null}
          </section>
        ))}
      </div>
    </div>
  )
}
