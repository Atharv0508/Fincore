import { Link, NavLink, Outlet, useLocation, useNavigate, useParams } from 'react-router-dom'

import { useAuth } from '../auth/context'
import { useConnections, useMe, useProposals, useSummary } from '../lib/queries'
import { DemoBanner } from './DemoBanner'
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
    <div className="min-h-screen bg-slate-50">
      <DemoBanner />
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-3">
          <Link to="/app" className="font-display text-lg font-extrabold text-slate-900">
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
                    `rounded-lg px-3 py-2 text-sm font-medium ${
                      isActive ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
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
            <span className="hidden text-slate-500 lg:inline">{me?.email}</span>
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