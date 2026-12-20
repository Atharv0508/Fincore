import { Navigate, Outlet } from 'react-router-dom'

import { FullPage } from '../components/ui'
import { useMe } from '../lib/queries'
import VerifyEmailGate from '../pages/VerifyEmailGate'
import { useAuth } from './context'
import { ChatProvider } from '../chat/ChatProvider'

function VerifiedOnly() {
  const { data: me, isPending } = useMe()
  if (isPending) return <FullPage>Loading…</FullPage>
  if (me && !me.email_verified) return <VerifyEmailGate email={me.email} />
  return (
    <ChatProvider>
      <Outlet />
    </ChatProvider>
  )
}

export function RequireAuth() {
  const { token } = useAuth()
  return token ? <VerifiedOnly /> : <Navigate to="/login" replace />
}