const TONES: Record<string, { bg: string; fg: string }> = {
  draft: { bg: '#efe4cf', fg: '#7a5418' },
  approved: { bg: '#d7e8dc', fg: '#2f6b4f' },
  rejected: { bg: '#f0d6d2', fg: '#a33b2d' },
  superseded: { bg: '#e2e6e7', fg: '#5c6e71' },
  pending: { bg: '#e2e6e7', fg: '#5c6e71' },
  running: { bg: '#d7ebea', fg: '#1a6b6a' },
  awaiting_review: { bg: '#efe4cf', fg: '#7a5418' },
  reinvestigation: { bg: '#e4dff0', fg: '#4a3f6b' },
  completed: { bg: '#d7e8dc', fg: '#2f6b4f' },
  escalated: { bg: '#f0d6d2', fg: '#a33b2d' },
  inconclusive: { bg: '#e2e6e7', fg: '#5c6e71' },
  high: { bg: '#f0d6d2', fg: '#a33b2d' },
  critical: { bg: '#f0d6d2', fg: '#8a2a1e' },
  medium: { bg: '#efe4cf', fg: '#7a5418' },
  low: { bg: '#d7e8dc', fg: '#2f6b4f' },
  suspicious: { bg: '#efe4cf', fg: '#7a5418' },
  confirmed: { bg: '#d7ebea', fg: '#1a6b6a' },
  not_submitted: { bg: '#d7ebea', fg: '#1a6b6a' },
}

export function StatusBadge({ value }: { value?: string | null }) {
  if (!value) return <span className="mono text-sm text-[var(--muted)]">—</span>
  const tone = TONES[value] ?? { bg: '#e2e6e7', fg: '#5c6e71' }
  return (
    <span
      className="mono inline-block px-2 py-0.5 text-xs tracking-wide"
      style={{ background: tone.bg, color: tone.fg }}
    >
      {value.replaceAll('_', ' ')}
    </span>
  )
}
