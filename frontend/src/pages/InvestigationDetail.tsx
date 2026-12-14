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
    title: '1. Why was this payment flagged?',
    hint: 'Initial model risk score that opened the case.',
  },
  {
    key: 'agents',
    title: '2. What did the investigation agents find?',
    hint: 'Customer, IP, device, and transaction findings.',
  },
  {
    key: 'evidence',
    title: '3. What evidence supports or contradicts suspicion?',
    hint: 'Suspicious signals versus confirmed context.',
  },
  {
    key: 'assessment',
    title: '4. Why this assessment?',
    hint: 'Correlation outcome and investigation risk level.',
  },
  {
    key: 'review',
    title: '5. What should you review before deciding?',
    hint: 'STR draft status and next analyst action.',
  },
]

function findingLines(summary: Record<string, unknown> | null): string[] {
  if (!summary) return []
  const findings = summary.findings
  if (Array.isArray(findings)) return findings.map(String).slice(0, 6)
  const indicators = summary.risk_indicators
  if (Array.isArray(indicators)) return indicators.map(String).slice(0, 6)
  return []
}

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
      await investigationsApi.start(id, 'sync')
      setMessage('Investigation run completed. Review the five questions below.')
      await load()
    } catch (err) {
      setMessage(String((err as Error).message || err))
    } finally {
      setBusy(false)
    }
  }

  if (error) return <EmptyState title="Case not found" detail={error} />
  if (!inv) return <p className="text-sm text-[var(--muted)]">Loading case…</p>

  const correlation = agents.find((a) => a.agent_name.includes('correlation'))
  const supporting = evidence.filter((e) => e.verification_status === 'suspicious')
  const confirming = evidence.filter((e) => e.verification_status === 'confirmed')
  const latestDraft = drafts[0]

  return (
    <div>
      <PageHeader
        title={inv.investigation_reference}
        subtitle="Evidence-backed case view for analyst decisioning."
        actions={
          <>
            <Link to="/investigations" className="btn btn-secondary">
              Back
            </Link>
            <button type="button" disabled={busy} onClick={startInvestigation} className="btn btn-primary">
              {busy ? 'Running…' : agents.length ? 'Re-run investigation' : 'Start investigation'}
            </button>
            {latestDraft ? (
              <Link to={`/reports/${latestDraft.id}`} className="btn btn-accent">
                Open STR draft
              </Link>
            ) : null}
          </>
        }
      />

      <div className="mb-5 flex flex-wrap items-center gap-2">
        <StatusBadge value={inv.investigation_status} />
        <StatusBadge value={inv.investigation_risk_level} />
        <span className="mono text-sm text-[var(--muted)]">Score {inv.initial_risk_score}</span>
      </div>
      {message ? (
        <p className="mb-5 rounded-lg border border-[var(--line)] bg-white px-4 py-3 text-sm text-[var(--navy)]">
          {message}
        </p>
      ) : null}

      <div className="space-y-4">
        {QUESTIONS.map((q) => (
          <section key={q.key} className="panel px-5 py-5">
            <h2 className="text-lg font-bold text-[var(--navy)]">{q.title}</h2>
            <p className="mt-1 text-sm text-[var(--muted)]">{q.hint}</p>

            {q.key === 'ml' ? (
              <div className="mt-4 text-sm">
                <p>
                  Initial risk score:{' '}
                  <span className="mono text-base font-bold">{inv.initial_risk_score}</span>
                </p>
                <Link className="link-accent mt-2 inline-block" to={`/transactions/${inv.transaction_id}`}>
                  View linked payment
                </Link>
              </div>
            ) : null}

            {q.key === 'agents' ? (
              <ul className="mt-4 space-y-3">
                {agents.length === 0 ? (
                  <li className="text-sm text-[var(--muted)]">
                    No agent results yet. Start the investigation to collect findings.
                  </li>
                ) : (
                  agents
                    .filter((a) => !a.agent_name.includes('str_'))
                    .map((a) => (
                      <li
                        key={`${a.agent_name}-${a.started_at}`}
                        className="rounded-lg border border-[var(--line)] bg-[#fbfcfd] px-4 py-3"
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold capitalize">
                            {a.agent_name.replaceAll('_', ' ')}
                          </span>
                          <StatusBadge value={a.execution_status} />
                        </div>
                        <ul className="mt-2 space-y-1 text-sm text-[var(--muted)]">
                          {findingLines(a.output_summary).length ? (
                            findingLines(a.output_summary).map((line) => <li key={line}>• {line}</li>)
                          ) : (
                            <li>No summary findings recorded.</li>
                          )}
                        </ul>
                      </li>
                    ))
                )}
              </ul>
            ) : null}

            {q.key === 'evidence' ? (
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                <div className="rounded-lg bg-[var(--warn-bg)] px-4 py-3">
                  <h3 className="text-sm font-bold text-[var(--warn)]">Supporting signals</h3>
                  <ul className="mt-2 space-y-2 text-sm">
                    {supporting.length === 0 ? (
                      <li className="text-[var(--muted)]">None yet</li>
                    ) : (
                      supporting.slice(0, 6).map((e) => (
                        <li key={e.id}>
                          <span className="font-medium">{e.evidence_type.replaceAll('_', ' ')}</span>
                          <span className="text-[var(--muted)]"> · {e.agent_name.replaceAll('_', ' ')}</span>
                        </li>
                      ))
                    )}
                  </ul>
                </div>
                <div className="rounded-lg bg-[var(--accent-soft)] px-4 py-3">
                  <h3 className="text-sm font-bold text-[var(--accent)]">Contextual evidence</h3>
                  <ul className="mt-2 space-y-2 text-sm">
                    {confirming.length === 0 ? (
                      <li className="text-[var(--muted)]">None yet</li>
                    ) : (
                      confirming.slice(0, 6).map((e) => (
                        <li key={e.id}>
                          <span className="font-medium">{e.evidence_type.replaceAll('_', ' ')}</span>
                        </li>
                      ))
                    )}
                  </ul>
                </div>
              </div>
            ) : null}

            {q.key === 'assessment' ? (
              <div className="mt-4 text-sm">
                <p className="mb-3">
                  Investigation risk: <StatusBadge value={inv.investigation_risk_level} />
                </p>
                {correlation?.output_summary ? (
                  <ul className="space-y-1 text-[var(--muted)]">
                    {findingLines(correlation.output_summary).map((line) => (
                      <li key={line}>• {line}</li>
                    ))}
                    {Array.isArray(correlation.output_summary.risk_indicators)
                      ? (correlation.output_summary.risk_indicators as unknown[])
                          .map(String)
                          .slice(0, 6)
                          .map((ind) => <li key={ind}>• Rule / indicator: {ind}</li>)
                      : null}
                  </ul>
                ) : (
                  <p className="text-[var(--muted)]">Assessment appears after agents complete.</p>
                )}
              </div>
            ) : null}

            {q.key === 'review' ? (
              <div className="mt-4 text-sm">
                {latestDraft ? (
                  <>
                    <div className="flex flex-wrap items-center gap-2">
                      <span>Latest STR draft v{latestDraft.report_version}</span>
                      <StatusBadge value={latestDraft.report_status} />
                    </div>
                    <p className="mt-2 text-[var(--muted)]">
                      Review the draft checklist, then take an analyst decision in STR Review.
                    </p>
                    <Link to={`/reports/${latestDraft.id}`} className="btn btn-accent mt-4">
                      Continue to STR review
                    </Link>
                  </>
                ) : (
                  <p className="text-[var(--muted)]">
                    No STR draft yet. Start the investigation to generate one.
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
