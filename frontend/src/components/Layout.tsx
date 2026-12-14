import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../lib/auth'

const NAV = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/transactions', label: 'Transactions' },
  { to: '/investigations', label: 'Investigations' },
  { to: '/reports', label: 'STR Review' },
]

export function Layout() {
  const { user, logout } = useAuth()

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[240px_1fr]">
      <aside className="border-b border-[var(--line)] bg-[var(--ink)] text-[var(--sand)] lg:min-h-screen lg:border-b-0 lg:border-r lg:border-[rgba(232,223,208,0.12)]">
        <div className="px-5 py-6">
          <p className="brand-mark text-2xl font-semibold tracking-tight">FinAgent-AI</p>
          <p className="mt-1 text-xs text-[rgba(232,223,208,0.65)]">
            Pakistan fraud investigation workbench
          </p>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-4 lg:flex-col lg:overflow-visible">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                [
                  'whitespace-nowrap px-3 py-2 text-sm transition-colors',
                  isActive
                    ? 'bg-[rgba(232,223,208,0.12)] text-[var(--sand)]'
                    : 'text-[rgba(232,223,208,0.7)] hover:bg-[rgba(232,223,208,0.06)] hover:text-[var(--sand)]',
                ].join(' ')
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto hidden border-t border-[rgba(232,223,208,0.12)] px-5 py-4 text-xs lg:block">
          <p className="text-[rgba(232,223,208,0.55)]">Signed in</p>
          <p className="mt-1 font-medium">{user?.full_name}</p>
          <p className="mono mt-0.5 text-[rgba(232,223,208,0.55)]">{user?.role}</p>
          <button
            type="button"
            onClick={logout}
            className="mt-3 text-[var(--sand-deep)] underline-offset-2 hover:underline"
          >
            Sign out
          </button>
        </div>
      </aside>

      <div className="min-w-0">
        <header className="flex items-center justify-between gap-4 border-b border-[var(--line)] px-4 py-3 lg:px-8">
          <p className="text-sm text-[var(--muted)]">
            STR drafts are preparation only — never auto-submitted to FMU.
          </p>
          <button
            type="button"
            onClick={logout}
            className="text-sm text-[var(--ink-soft)] underline-offset-2 hover:underline lg:hidden"
          >
            Sign out
          </button>
        </header>
        <main className="px-4 py-6 lg:px-8 lg:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
