export type ReconStatus = 'unpaid' | 'partial' | 'paid' | 'exception'

export interface TokenOut {
  access_token: string
  token_type: string
}

export interface User {
  id: string
  email: string
  name: string | null
  role: string
}

export interface Connection {
  id: string
  label: string
  environment: 'sandbox' | 'live'
  status: 'active' | 'error' | 'disconnected'
  client_id: string
  webhook_id: string | null
  last_synced_at: string | null
  created_at: string
}

// Money fields arrive as strings (e.g. "11.00") so no precision is lost.
export interface CurrencyTotals {
  currency: string
  invoiced: string
  outstanding: string
  collected_gross: string
  fees: string
  collected_net: string
}

export interface Summary {
  invoices_by_status: Record<ReconStatus, number>
  pending_suggestions: number
  unmatched_payments: number
  totals: CurrencyTotals[]
  last_synced_at: string | null
}

export interface Invoice {
  id: string
  external_id: string
  invoice_number: string | null
  customer_name: string | null
  customer_email: string | null
  amount: string
  currency: string
  status: string
  recon_status: ReconStatus
  issued_at: string | null
  due_at: string | null
  paid_amount: string
}

export interface Payment {
  id: string
  external_id: string
  invoice_id: string | null
  gross_amount: string
  fee_amount: string
  net_amount: string
  currency: string
  status: string
  payer_email: string | null
  paid_at: string | null
}

export interface Page<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}

export interface SyncResult {
  invoices: number
  payments: number
}

export interface ReconcileResult {
  auto_confirmed: number
  suggested: number
  status_changes: number
  unmatched_payments: number
}