import { Link } from 'react-router-dom'
import { PageHeader } from '../components/PageHeader'

const TABS = [
  {
    name: 'Dashboard',
    path: '/',
    purpose: 'See the health of fraud operations at a glance.',
    does: [
      'Shows live counts of transactions, open cases, and STR drafts waiting for review',
      'Highlights high-risk activity that needs analyst attention',
      'Gives quick entry points into Investigations and STR Review',
    ],
  },
  {
    name: 'Transactions',
    path: '/transactions',
    purpose: 'Inspect payment activity across Pakistan banking channels.',
    does: [
      'Lists recent payments with amount (PKR), channel, and risk category',
      'Filters by Raast, IBFT, ATM, branchless banking, POS, and other local rails',
      'Opens a payment detail view with ML score context when available',
    ],
  },
  {
    name: 'Investigations',
    path: '/investigations',
    purpose: 'Work a suspicious case end-to-end using evidence.',
    does: [
      'Lists cases created when risk crosses the investigation threshold',
      'Lets you start the multi-agent investigation run',
      'Answers five analyst questions: why flagged, what agents found, evidence for/against, assessment rationale, and what to review next',
    ],
  },
  {
    name: 'STR Review',
    path: '/reports',
    purpose: 'Prepare and decide on Suspicious Transaction Report drafts.',
    does: [
      'Shows STR preparation drafts (not SAR filings)',
      'Supports approve, reject, edit (new version), escalate, inconclusive, and reinvestigate',
      'Keeps filing status as not submitted — FinAgent-AI never auto-files with FMU',
    ],
  },
  {
    name: 'Help',
    path: '/guide',
    purpose: 'Learn the product language and workflow.',
    does: [
      'Explains the problem FinAgent-AI solves',
      'Describes how scoring, agents, and human review fit together',
      'Clarifies roles, statuses, and compliance boundaries',
    ],
  },
]

const QUESTIONS = [
  {
    q: 'Why did the model flag this payment?',
    a: 'The risk score and model context explain the initial alert — unusual amount, channel, device, velocity, or similar signals.',
  },
  {
    q: 'What did investigation agents discover?',
    a: 'Specialist agents inspect customer behaviour, IP reputation, device history, and transaction/auth sequences.',
  },
  {
    q: 'What evidence supports or contradicts fraud?',
    a: 'Each finding is stored as evidence with a verification status so analysts can see supporting vs contextual facts.',
  },
  {
    q: 'Why did the system reach this assessment?',
    a: 'Correlation rules combine agent signals into an investigation risk level and explicit rule outcomes.',
  },
  {
    q: 'What should the analyst review before deciding?',
    a: 'The STR draft checklist, missing information, and recommended next steps before a human disposition.',
  },
]

export function HelpPage() {
  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader
        title="Help & product guide"
        subtitle="A practical orientation for analysts, investigators, and compliance reviewers using FinAgent-AI."
      />

      <section className="panel mb-5 px-6 py-6">
        <p className="text-xs font-bold uppercase tracking-[0.14em] text-[var(--accent)]">
          What problem this solves
        </p>
        <h2 className="mt-2 text-2xl font-extrabold tracking-tight text-[var(--navy)]">
          Fraud alerts without a clear investigation trail
        </h2>
        <div className="mt-4 space-y-3 text-[0.95rem] leading-relaxed text-[var(--muted)]">
          <p>
            Banks receive thousands of digital payments across Raast, IBFT, mobile banking, ATM, and
            branchless channels. A model score alone is not enough for an analyst to act.
          </p>
          <p>
            FinAgent-AI turns a high-risk payment into an evidence-backed case: why it was flagged,
            what specialist agents found, which signals conflict, and what an analyst should review
            before approving or rejecting an STR preparation draft.
          </p>
        </div>
      </section>

      <section className="panel mb-5 px-6 py-6">
        <p className="text-xs font-bold uppercase tracking-[0.14em] text-[var(--accent)]">
          How it solves it
        </p>
        <ol className="mt-4 space-y-4">
          {[
            {
              t: '1. Score the payment',
              d: 'Ingested transactions are scored in PKR with Pakistan channel context. High risk can open an investigation automatically.',
            },
            {
              t: '2. Run specialist agents',
              d: 'Customer, IP, device, and transaction/auth agents collect structured evidence. Correlation rules combine those findings.',
            },
            {
              t: '3. Prepare an STR draft',
              d: 'The system produces an internal STR preparation draft with checklist, evidence IDs, and missing information.',
            },
            {
              t: '4. Human decision (HITL)',
              d: 'An authorised analyst approves, rejects, edits, escalates, marks inconclusive, or requests reinvestigation. Nothing is auto-filed with FMU.',
            },
          ].map((step) => (
            <li key={step.t} className="border-t border-[var(--line)] pt-4 first:border-0 first:pt-0">
              <p className="font-bold text-[var(--navy)]">{step.t}</p>
              <p className="mt-1 text-sm leading-relaxed text-[var(--muted)]">{step.d}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="mb-5">
        <h2 className="mb-3 text-lg font-bold text-[var(--navy)]">What each tab means</h2>
        <div className="stagger space-y-3">
          {TABS.map((tab) => (
            <article key={tab.name} className="panel px-5 py-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="text-base font-bold text-[var(--navy)]">{tab.name}</h3>
                  <p className="mt-1 text-sm text-[var(--muted)]">{tab.purpose}</p>
                </div>
                <Link to={tab.path} className="btn btn-secondary">
                  Open
                </Link>
              </div>
              <ul className="mt-3 space-y-1.5 text-sm text-[var(--text)]">
                {tab.does.map((item) => (
                  <li key={item} className="flex gap-2">
                    <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--accent)]" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </section>

      <section className="panel mb-5 px-6 py-6">
        <h2 className="text-lg font-bold text-[var(--navy)]">The five questions on every case</h2>
        <div className="mt-4 space-y-4">
          {QUESTIONS.map((item) => (
            <div key={item.q} className="border-t border-[var(--line)] pt-4 first:border-0 first:pt-0">
              <p className="font-semibold text-[var(--navy)]">{item.q}</p>
              <p className="mt-1 text-sm leading-relaxed text-[var(--muted)]">{item.a}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="grid gap-3 md:grid-cols-2">
        <article className="panel px-5 py-5">
          <h2 className="font-bold text-[var(--navy)]">Roles</h2>
          <ul className="mt-3 space-y-2 text-sm text-[var(--muted)]">
            <li>
              <span className="font-semibold text-[var(--text)]">Fraud analyst / Admin</span> — approve,
              reject, edit, escalate STR drafts
            </li>
            <li>
              <span className="font-semibold text-[var(--text)]">Investigator</span> — work cases and
              request reinvestigation
            </li>
            <li>
              <span className="font-semibold text-[var(--text)]">Viewer</span> — read-only visibility
              where permitted
            </li>
          </ul>
        </article>
        <article className="panel px-5 py-5">
          <h2 className="font-bold text-[var(--navy)]">Important boundaries</h2>
          <ul className="mt-3 space-y-2 text-sm text-[var(--muted)]">
            <li>STR means Suspicious Transaction Report preparation — not a US SAR form.</li>
            <li>Drafts are never auto-submitted to FMU from this application.</li>
            <li>A model score is a risk signal, not proof of customer guilt.</li>
            <li>FinAgent-AI is not an SBP/FMU-certified product.</li>
          </ul>
        </article>
      </section>

      <section className="panel mt-5 px-6 py-5">
        <h2 className="font-bold text-[var(--navy)]">Suggested first session</h2>
        <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm text-[var(--muted)]">
          <li>
            Open <Link className="link-accent" to="/transactions">Transactions</Link> and filter by
            Raast or IBFT.
          </li>
          <li>
            Go to <Link className="link-accent" to="/investigations">Investigations</Link>, open a
            case, and start the agent run.
          </li>
          <li>
            Review the five questions, then open the linked{' '}
            <Link className="link-accent" to="/reports">STR draft</Link>.
          </li>
          <li>Use the HITL actions that match your role, and leave a short comment.</li>
        </ol>
      </section>
    </div>
  )
}
