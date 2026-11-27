import { Link, Navigate } from 'react-router-dom'

import { useAuth } from '../auth/context'
import { btnPrimary, btnSecondary } from '../components/styles'
import { FullPage } from '../components/ui'
import { useConnections } from '../lib/queries'

export default function RootRedirect() {
  const { logout } = useAuth()
  const { data, isPending, error, refetch } = useConnections()

  if (isPending) return <FullPage>Loading…</FullPage>
  if (error) {
    return (
      <FullPage>
        <p className="text-red-600">{error.message}</p>
        <button className={btnSecondary} onClick={() => void refetch()}>
          Try again
        </button>
      </FullPage>
    )
  }

  const active = data.filter((c) => c.status !== 'disconnected')
  if (active.length === 0) {
    return (
      <FullPage>
        <p>No PayPal connection yet.</p>
        <div className="flex justify-center gap-2">
          <Link to="/connections/new" className={btnPrimary}>
            Connect PayPal
          </Link>
          <button className={btnSecondary} onClick={logout}>
            Sign out
          </button>
        </div>
      </FullPage>
    )
  }
  return <Navigate to={`/c/${active[0].id}`} replace />
}