import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../lib/auth'

const NAV = [
  { to: '/', label: 'Dashboard', end: true, desc: 'Overview' },
  { to: '/transactions', label: 'Transactions', desc: 'Payment activity' },
  { to: '/investigations', label: 'Investigations', desc: 'Case workbench' },
  { to: '/reports', label: 'STR Review', desc: 'Compliance drafts' },
  { to: '/guide', label: 'Help', desc: 'Guide for analysts' },
]

function roleLabel(role?: string) {
  if (!role) return ''
  return role.replaceAll('_', ' ')
}

export function Layout() {
  const { user, logout } = useAuth()

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[260px_minmax(0,1fr)]">
      <aside className="relative flex flex-col bg-[var(--navy)] text-[#e8f0f3] lg:min-h-screen">
        <div className="absolute inset-x-0 top-0 h-40 bg-[radial-gradient(circle_at_20%_0%,rgba(14,124,102,0.35),transparent_60%)]" />
        <div className="relative px-5 pb-4 pt-7">
          <p className="brand-mark text-[1.55rem] font-extrabold tracking-tight">FinAgent-AI</p>
          <p className="mt-1 text-[11px] font-medium uppercase tracking-[0.14em] text-[rgba(232,240,243,0.55)]">
            Fraud Operations
          </p>
        </div>

        <nav className="relative flex gap-1 overflow-x-auto px-3 pb-4 lg:flex-1 lg:flex-col lg:gap-1 lg:overflow-visible lg:px-3">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                [
                  'group min-w-[7.5rem] rounded-lg px-3 py-2.5 transition-colors lg:min-w-0',
                  isActive
                    ? 'bg-[rgba(255,255,255,0.1)] text-white'
                    : 'text-[rgba(232,240,243,0.72)] hover:bg-[rgba(255,255,255,0.06)] hover:text-white',
                ].join(' ')
              }
            >
              <span className="block text-sm font-semibold">{item.label}</span>
              <span className="mt-0.5 hidden text-[11px] text-[rgba(232,240,243,0.45)] lg:block">
                {item.desc}
              </span>
            </NavLink>
          ))}
        </nav>

        <div className="relative mt-auto hidden border-t border-[rgba(255,255,255,0.08)] px-5 py-5 lg:block">
          <p className="text-[11px] uppercase tracking-[0.12em] text-[rgba(232,240,243,0.4)]">
            Signed in
          </p>
          <p className="mt-1.5 text-sm font-semibold">{user?.full_name}</p>
          <p className="mt-0.5 text-xs capitalize text-[rgba(232,240,243,0.55)]">
            {roleLabel(user?.role)}
          </p>
          <button type="button" onClick={logout} className="btn btn-secondary mt-4 w-full !bg-transparent !text-[#e8f0f3] !border-[rgba(255,255,255,0.18)] hover:!bg-[rgba(255,255,255,0.06)]">
            Sign out
          </button>
        </div>
      </aside>

      <div className="min-w-0">
        <header className="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-[var(--line)] bg-[rgba(245,247,249,0.86)] px-4 py-3 backdrop-blur-md lg:px-8">
          <div>
            <p className="text-sm font-semibold text-[var(--navy)]">Investigation Workbench</p>
            <p className="text-xs text-[var(--muted)]">Pakistan banking channels · PKR</p>
          </div>
          <div className="flex items-center gap-2">
            <NavLink to="/guide" className="btn btn-secondary hidden sm:inline-flex">
              Help guide
            </NavLink>
            <button type="button" onClick={logout} className="btn btn-secondary lg:hidden">
              Sign out
            </button>
          </div>
        </header>
        <main className="animate-in px-4 py-6 lg:px-8 lg:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
