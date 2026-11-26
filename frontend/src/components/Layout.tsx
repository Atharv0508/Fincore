import { NavLink, Outlet, useLocation, useNavigate, useParams } from 'react-router-dom'

import { useAuth } from '../auth/context'
import { useConnections, useMe } from '../lib/queries'
import { btnSecondary, inputCls } from './styles'

const TABS = [
  { path: '', label: 'Dashboard' },
  { path: 'invoices', label: 'Invoices' },
  { path: 'payments', label: 'Payments' },
]

export default function Layout() {
  const { connectionId = '' } = useParams()
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const { logout } = useAuth()
  const { data: me } = useMe()
  const { data: connections } = useConnections()

  const active = (connections ?? []).filter((c) => c.status !== 'disconnected')
  const current = active.find((c) => c.id === connectionId)

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-3">
          <span className="text-lg font-bold text-slate-900">FinCore</span>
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
          <nav className="flex gap-1">
            {TABS.map((tab) => (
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
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3 text-sm">
            <span className="hidden text-slate-500 sm:inline">{me?.email}</span>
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