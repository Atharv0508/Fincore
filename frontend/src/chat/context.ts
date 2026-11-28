import { createContext, useContext } from 'react'

import type { ChatMessage, Proposal, ToolCallInfo } from '../lib/types'

export type Turn = ChatMessage & { tools?: ToolCallInfo[]; proposals?: Proposal[] }

export interface ChatFailure {
  message: string
  text: string
}

export interface ChatStore {
  conversations: Record<string, Turn[]>
  pending: Record<string, boolean>
  failures: Record<string, ChatFailure>
  send: (connectionId: string, text: string) => Promise<void>
  clear: (connectionId: string) => void
}

export const ChatContext = createContext<ChatStore | null>(null)

export function useChatStore(): ChatStore {
  const store = useContext(ChatContext)
  if (!store) throw new Error('useChatStore must be used inside ChatProvider')
  return store
}