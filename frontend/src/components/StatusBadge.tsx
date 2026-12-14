const TONES: Record<string, { bg: string; fg: string }> = {
  draft: { bg: 'var(--warn-bg)', fg: 'var(--warn)' },
  approved: { bg: 'var(--ok-bg)', fg: 'var(--ok)' },
  rejected: { bg: 'var(--danger-bg)', fg: 'var(--danger)' },
  superseded: { bg: 'var(--info-bg)', fg: 'var(--muted)' },
  pending: { bg: 'var(--info-bg)', fg: 'var(--muted)' },
  running: { bg: 'var(--accent-soft)', fg: 'var(--accent)' },
  awaiting_review: { bg: 'var(--warn-bg)', fg: 'var(--warn)' },
  reinvestigation: { bg: 'var(--info-bg)', fg: 'var(--navy-soft)' },
  completed: { bg: 'var(--ok-bg)', fg: 'var(--ok)' },
  escalated: { bg: 'var(--danger-bg)', fg: 'var(--danger)' },
  inconclusive: { bg: 'var(--info-bg)', fg: 'var(--muted)' },
  high: { bg: 'var(--danger-bg)', fg: 'var(--danger)' },
  critical: { bg: 'var(--danger-bg)', fg: '#7f1d1d' },
  medium: { bg: 'var(--warn-bg)', fg: 'var(--warn)' },
  low: { bg: 'var(--ok-bg)', fg: 'var(--ok)' },
  suspicious: { bg: 'var(--warn-bg)', fg: 'var(--warn)' },
  confirmed: { bg: 'var(--accent-soft)', fg: 'var(--accent)' },
  not_submitted: { bg: 'var(--accent-soft)', fg: 'var(--accent)' },
  failed: { bg: 'var(--danger-bg)', fg: 'var(--danger)' },
}

export function StatusBadge({ value }: { value?: string | null }) {
  if (!value) return <span className="mono text-sm text-[var(--muted)]">—</span>
  const tone = TONES[value] ?? { bg: 'var(--info-bg)', fg: 'var(--muted)' }
  return (
    <span
      className="mono inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium tracking-wide"
      style={{ background: tone.bg, color: tone.fg }}
    >
      {value.replaceAll('_', ' ')}
    </span>
  )
}
