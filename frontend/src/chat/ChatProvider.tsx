import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'

import { api } from '../lib/api'
import { invalidateConnection } from '../lib/queries'
import type { ChatResponse } from '../lib/types'
import { ChatContext, type ChatFailure, type ChatStore, type Turn } from './context'
import { loadConversations, saveConversations } from './storage'

const MAX_STORED = 50 // turns kept per connection
const MAX_SENT = 20 // turns sent to the API (its limit)

function without<T>(record: Record<string, T>, key: string): Record<string, T> {
  return Object.fromEntries(Object.entries(record).filter(([k]) => k !== key))
}

function dropTrailingQuestion(turns: Turn[], text: string): Turn[] {
  const last = turns[turns.length - 1]
  return last && last.role === 'user' && last.content === text ? turns.slice(0, -1) : turns
}

export function ChatProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [conversations, setConversations] = useState<Record<string, Turn[]>>(loadConversations)
  const [pending, setPending] = useState<Record<string, boolean>>({})
  const [failures, setFailures] = useState<Record<string, ChatFailure>>({})
  const conversationsRef = useRef(conversations)
  const inFlight = useRef(new Set<string>())

  useEffect(() => {
    conversationsRef.current = conversations
    saveConversations(conversations)
  }, [conversations])

  const send = useCallback(
    async (connectionId: string, raw: string) => {
      const text = raw.trim()
      if (!text || inFlight.current.has(connectionId)) return
      inFlight.current.add(connectionId)

      const history = conversationsRef.current[connectionId] ?? []
      const withQuestion: Turn[] = [...history, { role: 'user', content: text }]
      setConversations((c) => ({ ...c, [connectionId]: withQuestion.slice(-MAX_STORED) }))
      setFailures((f) => without(f, connectionId))
      setPending((p) => ({ ...p, [connectionId]: true }))

      try {
        const res = await api<ChatResponse>(`/connections/${connectionId}/chat`, {
          method: 'POST',
          body: {
            messages: withQuestion
              .slice(-MAX_SENT)
              .map(({ role, content }) => ({ role, content })),
          },
        })
        const reply: Turn = {
          role: 'assistant',
          content: res.reply,
          tools: res.tool_calls,
          proposals: res.proposals,
        }
        setConversations((c) => ({
          ...c,
          [connectionId]: [...(c[connectionId] ?? []), reply].slice(-MAX_STORED),
        }))
      } catch (e) {
        // Remove the unanswered question and offer a retry instead.
        setConversations((c) => ({
          ...c,
          [connectionId]: dropTrailingQuestion(c[connectionId] ?? [], text),
        }))
        setFailures((f) => ({
          ...f,
          [connectionId]: { message: e instanceof Error ? e.message : 'Request failed', text },
        }))
      } finally {
        inFlight.current.delete(connectionId)
        setPending((p) => without(p, connectionId))
        void invalidateConnection(queryClient, connectionId) // the agent may have queued proposals
      }
    },
    [queryClient],
  )

  const clear = useCallback((connectionId: string) => {
    setConversations((c) => without(c, connectionId))
    setFailures((f) => without(f, connectionId))
  }, [])

  const value = useMemo<ChatStore>(
    () => ({ conversations, pending, failures, send, clear }),
    [conversations, pending, failures, send, clear],
  )
  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>
}