export function EmptyState({ title, detail }: { title: string; detail?: string }) {
  return (
    <div className="panel px-6 py-12 text-center">
      <p className="text-base font-semibold text-[var(--navy)]">{title}</p>
      {detail ? <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-[var(--muted)]">{detail}</p> : null}
    </div>
  )
}
