import { Navigate, Outlet } from 'react-router-dom'

import { ChatProvider } from '../chat/ChatProvider'
import { useAuth } from './context'

export function RequireAuth() {
  const { token } = useAuth()
  if (!token) return <Navigate to="/login" replace />
  return (
    <ChatProvider>
      <Outlet />
    </ChatProvider>
  )
}