import type { Turn } from './context'

const STORAGE_KEY = 'fincore_chat'

function isTurn(value: unknown): value is Turn {
  if (!value || typeof value !== 'object') return false
  const v = value as Record<string, unknown>
  return (v.role === 'user' || v.role === 'assistant') && typeof v.content === 'string'
}

export function loadConversations(): Record<string, Turn[]> {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY)
    if (!raw) return {}
    const data: unknown = JSON.parse(raw)
    if (!data || typeof data !== 'object' || Array.isArray(data)) return {}
    const result: Record<string, Turn[]> = {}
    for (const [connectionId, turns] of Object.entries(data)) {
      if (Array.isArray(turns)) result[connectionId] = turns.filter(isTurn)
    }
    return result
  } catch {
    return {}
  }
}

export function saveConversations(conversations: Record<string, Turn[]>): void {
  try {
    if (Object.keys(conversations).length === 0) sessionStorage.removeItem(STORAGE_KEY)
    else sessionStorage.setItem(STORAGE_KEY, JSON.stringify(conversations))
  } catch {
    // storage unavailable or full: the chat still works, it just won't survive a reload
  }
}

export function clearChatStorage(): void {
  try {
    sessionStorage.removeItem(STORAGE_KEY)
  } catch {
    // nothing to clear
  }
}