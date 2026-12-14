export function EmptyState({ title, detail }: { title: string; detail?: string }) {
  return (
    <div className="surface px-5 py-10 text-center">
      <p className="font-medium text-[var(--ink)]">{title}</p>
      {detail ? <p className="mt-2 text-sm text-[var(--muted)]">{detail}</p> : null}
    </div>
  )
}
