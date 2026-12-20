import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import { clearChatStorage } from '../chat/storage'
import { api, setUnauthorizedHandler, tokenStore } from '../lib/api'
import type { TokenOut } from '../lib/types'
import { AuthContext } from './context'

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [token, setToken] = useState<string | null>(() => tokenStore.get())

  const logout = useCallback(() => {
    tokenStore.clear()
    clearChatStorage()
    setToken(null)
    queryClient.clear()
  }, [queryClient])

    const finish = useCallback((data: TokenOut) => {
    tokenStore.set(data.access_token)
    setToken(data.access_token)
  }, [])

  const login = useCallback(
    async (credential: string) =>
      finish(await api<TokenOut>('/auth/google', { method: 'POST', body: { credential } })),
    [finish],
  )

  const loginWithPassword = useCallback(
    async (email: string, password: string) =>
      finish(await api<TokenOut>('/auth/login', { method: 'POST', body: { email, password } })),
    [finish],
  )

  const register = useCallback(
    async (email: string, password: string, name: string) =>
      finish(
        await api<TokenOut>('/auth/register', { method: 'POST', body: { email, password, name } }),
      ),
    [finish],
  ) 

  const loginDemo = useCallback(
    async () => finish(await api<TokenOut>('/auth/demo', { method: 'POST' })),
    [finish],
  )

  useEffect(() => {
    setUnauthorizedHandler(logout)
    return () => setUnauthorizedHandler(null)
  }, [logout])

  const value = useMemo(
    () => ({ token, login, loginWithPassword, register, loginDemo, logout }),
    [token, login, loginWithPassword, register, loginDemo, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}