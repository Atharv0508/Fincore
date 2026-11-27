import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from '@tanstack/react-query'

import { api } from './api'
import type {
  AuditEntry,
  ChatMessage,
  ChatResponse,
  Connection,
  ConnectionCreate,
  Invoice,
  Match,
  Page,
  Payment,
  Proposal,
  ReconcileResult,
  Summary,
  SyncResult,
  User,
} from './types'

export type InvoiceParams = {
  recon_status?: string
  search?: string
  limit: number
  offset: number
}

export type PaymentParams = {
  match_state?: string
  limit: number
  offset: number
}

export type MatchParams = {
  status?: string
  limit: number
  offset: number
}

export type ProposalParams = {
  status?: string
  limit: number
  offset: number
}

export type AuditParams = {
  entity_type?: string
  limit: number
  offset: number
}

// Every per-connection query key has the connection id as its second element.
function invalidateConnection(queryClient: QueryClient, connectionId: string) {
  return queryClient.invalidateQueries({
    predicate: (query) => query.queryKey[1] === connectionId,
  })
}

export const useMe = () => useQuery({ queryKey: ['me'], queryFn: () => api<User>('/auth/me') })

export const useConnections = () =>
  useQuery({ queryKey: ['connections'], queryFn: () => api<Connection[]>('/connections') })

export const useCreateConnection = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: ConnectionCreate) =>
      api<Connection>('/connections', { method: 'POST', body }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['connections'] }),
  })
}

export const useSummary = (connectionId: string) =>
  useQuery({
    queryKey: ['summary', connectionId],
    queryFn: () => api<Summary>(`/connections/${connectionId}/summary`),
  })

export const useInvoices = (connectionId: string, params: InvoiceParams) =>
  useQuery({
    queryKey: ['invoices', connectionId, params],
    queryFn: () => api<Page<Invoice>>(`/connections/${connectionId}/invoices`, { query: params }),
    placeholderData: keepPreviousData,
  })

export const usePayments = (connectionId: string, params: PaymentParams) =>
  useQuery({
    queryKey: ['payments', connectionId, params],
    queryFn: () => api<Page<Payment>>(`/connections/${connectionId}/payments`, { query: params }),
    placeholderData: keepPreviousData,
  })

export const useMatches = (connectionId: string, params: MatchParams) =>
  useQuery({
    queryKey: ['matches', connectionId, params],
    queryFn: () => api<Page<Match>>(`/connections/${connectionId}/matches`, { query: params }),
    placeholderData: keepPreviousData,
  })

export const useProposals = (connectionId: string, params: ProposalParams) =>
  useQuery({
    queryKey: ['proposals', connectionId, params],
    queryFn: () => api<Page<Proposal>>(`/connections/${connectionId}/proposals`, { query: params }),
    placeholderData: keepPreviousData,
  })

export const useAuditLog = (connectionId: string, params: AuditParams) =>
  useQuery({
    queryKey: ['audit', connectionId, params],
    queryFn: () => api<Page<AuditEntry>>(`/connections/${connectionId}/audit-log`, { query: params }),
    placeholderData: keepPreviousData,
  })

function useJob<T>(connectionId: string, job: 'sync' | 'reconcile') {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api<T>(`/connections/${connectionId}/${job}`, { method: 'POST' }),
    onSettled: () => invalidateConnection(queryClient, connectionId),
  })
}

export const useSync = (connectionId: string) => useJob<SyncResult>(connectionId, 'sync')
export const useReconcile = (connectionId: string) =>
  useJob<ReconcileResult>(connectionId, 'reconcile')

function useMatchDecision(connectionId: string, decision: 'confirm' | 'reject') {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (matchId: string) =>
      api<Match>(`/connections/${connectionId}/matches/${matchId}/${decision}`, {
        method: 'POST',
      }),
    onSettled: () => invalidateConnection(queryClient, connectionId),
  })
}

export const useConfirmMatch = (connectionId: string) => useMatchDecision(connectionId, 'confirm')
export const useRejectMatch = (connectionId: string) => useMatchDecision(connectionId, 'reject')

function useProposalDecision(connectionId: string, decision: 'approve' | 'reject') {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (proposalId: string) =>
      api<Proposal>(`/connections/${connectionId}/proposals/${proposalId}/${decision}`, {
        method: 'POST',
      }),
    onSettled: () => invalidateConnection(queryClient, connectionId),
  })
}

export const useApproveProposal = (connectionId: string) =>
  useProposalDecision(connectionId, 'approve')
export const useRejectProposal = (connectionId: string) =>
  useProposalDecision(connectionId, 'reject')

export const useChat = (connectionId: string) => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (messages: ChatMessage[]) =>
      api<ChatResponse>(`/connections/${connectionId}/chat`, { method: 'POST', body: { messages } }),
    onSettled: () => invalidateConnection(queryClient, connectionId),
  })
}