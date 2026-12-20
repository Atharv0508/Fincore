import { Link, NavLink, Outlet, useLocation, useNavigate, useParams } from 'react-router-dom'

import { useAuth } from '../auth/context'
import { useConnections, useMe, useProposals, useSummary } from '../lib/queries'
import { DemoBanner } from './DemoBanner'
import { Mark } from './Mark'
import { btnSecondary, inputCls } from './styles'

const TABS: { path: string; label: string; badge?: 'review' | 'proposals' }[] = [
  { path: '', label: 'Dashboard' },
  { path: 'invoices', label: 'Invoices' },
  { path: 'payments', label: 'Payments' },
  { path: 'review', label: 'Review', badge: 'review' },
  { path: 'proposals', label: 'Proposals', badge: 'proposals' },
  { path: 'chat', label: 'Assistant' },
  { path: 'audit', label: 'Audit log' },
]

export default function Layout() {
  const { connectionId = '' } = useParams()
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const { logout } = useAuth()
  const { data: me } = useMe()
  const { data: connections } = useConnections()
  const summary = useSummary(connectionId)
  const pendingProposals = useProposals(connectionId, { status: 'pending', limit: 1, offset: 0 })

  const badges = {
    review: summary.data?.pending_suggestions ?? 0,
    proposals: pendingProposals.data?.total ?? 0,
  }
  const active = (connections ?? []).filter((c) => c.status !== 'disconnected')
  const current = active.find((c) => c.id === connectionId)

  return (
    <div className="min-h-screen bg-paper">
      <DemoBanner />
      <header className="border-b border-rule bg-sheet">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-3">
          <Link to="/app" className="flex items-center gap-2 font-display text-lg font-extrabold text-ink">
            <Mark />
            FinCore
          </Link>
          <div className="flex items-center gap-2">
            <select
              aria-label="PayPal connection"
              className={inputCls}
              value={current?.id ?? ''}
              onChange={(e) => navigate(pathname.replace(connectionId, e.target.value))}
            >
              {!current && <option value="">Select connection…</option>}
              {active.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.label} ({c.environment})
                </option>
              ))}
            </select>
            <Link to="/connections/new" className="text-sm text-slate-600 underline">
              + Add
            </Link>
          </div>
          <nav className="flex flex-wrap gap-1">
            {TABS.map((tab) => {
              const count = tab.badge ? badges[tab.badge] : 0
              return (
                <NavLink
                  key={tab.label}
                  to={tab.path ? `/c/${connectionId}/${tab.path}` : `/c/${connectionId}`}
                  end={tab.path === ''}
                  className={({ isActive }) =>
                    `border-b-2 px-3 py-2 text-sm font-medium ${
                      isActive
                        ? 'border-brand text-ink'
                        : 'border-transparent text-muted hover:text-ink'
                    }`
                  }
                >
                  {tab.label}
                  {count > 0 && (
                    <span className="ml-1.5 rounded-full bg-red-600 px-1.5 py-0.5 text-xs text-white">
                      {count}
                    </span>
                  )}
                </NavLink>
              )
            })}
          </nav>
          <div className="ml-auto flex items-center gap-3 text-sm">
            <span className="hidden text-muted lg:inline">{me?.email}</span>
            <button className={btnSecondary} onClick={logout}>
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}