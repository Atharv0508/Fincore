import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import { api, setUnauthorizedHandler, tokenStore } from '../lib/api'
import type { TokenOut } from '../lib/types'
import { AuthContext } from './context'
import { clearChatStorage } from '../chat/storage'

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [token, setToken] = useState<string | null>(() => tokenStore.get())

  const logout = useCallback(() => {
    tokenStore.clear()
    clearChatStorage()
    setToken(null)
    queryClient.clear()
  }, [queryClient])

  const login = useCallback(async (credential: string) => {
    const data = await api<TokenOut>('/auth/google', { method: 'POST', body: { credential } })
    tokenStore.set(data.access_token)
    setToken(data.access_token)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(logout)
    return () => setUnauthorizedHandler(null)
  }, [logout])

  const value = useMemo(() => ({ token, login, logout }), [token, login, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}