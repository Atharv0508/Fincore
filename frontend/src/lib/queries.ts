import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './api'
import type {
  Connection,
  Invoice,
  Page,
  Payment,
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

export const useMe = () => useQuery({ queryKey: ['me'], queryFn: () => api<User>('/auth/me') })

export const useConnections = () =>
  useQuery({ queryKey: ['connections'], queryFn: () => api<Connection[]>('/connections') })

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

function useJob<T>(connectionId: string, job: 'sync' | 'reconcile') {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api<T>(`/connections/${connectionId}/${job}`, { method: 'POST' }),
    onSuccess: () => {
      for (const key of ['summary', 'invoices', 'payments']) {
        void queryClient.invalidateQueries({ queryKey: [key, connectionId] })
      }
    },
  })
}

export const useSync = (connectionId: string) => useJob<SyncResult>(connectionId, 'sync')
export const useReconcile = (connectionId: string) =>
  useJob<ReconcileResult>(connectionId, 'reconcile')