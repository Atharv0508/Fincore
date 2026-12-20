import { Link } from 'react-router-dom'

import { useAuth } from '../auth/context'
import { useMe } from '../lib/queries'

export function DemoBanner() {
  const { logout } = useAuth()
  const { data } = useMe()
  if (!data?.is_demo) return null
  return (
    <div className="bg-ink px-4 py-2 text-center text-sm text-paper">
      You’re exploring a read-only demo with sample data.{' '}
      <Link to="/signup" onClick={logout} className="font-semibold underline">
        Create a free account
      </Link>{' '}
      to connect your own PayPal.
    </div>
  )
}