export type ReconStatus = 'unpaid' | 'partial' | 'paid' | 'exception' | 'refunded'

export interface TokenOut {
  access_token: string
  token_type: string
}

export interface User {
  id: string
  email: string
  name: string | null
  role: string
  is_demo: boolean
  email_verified: boolean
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
  refunded: string
  fees: string
  collected_net: string
}

export interface Summary {
  invoices_by_status: Record<ReconStatus, number>
  pending_suggestions: number
  unmatched_payments: number
  unlinked_refunds: number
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
  refunds: number
}

export interface ReconcileResult {
  auto_confirmed: number
  suggested: number
  status_changes: number
  unmatched_payments: number
}

export type Tone = 'green' | 'amber' | 'slate' | 'red' | 'blue'

export type MatchStatus = 'suggested' | 'confirmed' | 'rejected'
export type MatchType = 'exact' | 'fuzzy' | 'ai_suggested' | 'manual'

export interface InvoiceBrief {
  id: string
  invoice_number: string | null
  customer_name: string | null
  customer_email: string | null
  amount: string
  currency: string
  issued_at: string | null
}

export interface PaymentBrief {
  id: string
  external_id: string
  gross_amount: string
  currency: string
  payer_email: string | null
  paid_at: string | null
}

export interface Match {
  id: string
  status: MatchStatus
  match_type: MatchType
  confidence: string
  reason: string | null
  decided_by: string | null
  created_at: string
  invoice: InvoiceBrief
  payment: PaymentBrief | null
}

export type ProposalType = 'confirm_match' | 'reject_match' | 'run_sync' | 'run_reconcile'
export type ProposalStatus = 'pending' | 'approved' | 'rejected' | 'failed'

export interface Proposal {
  id: string
  action_type: ProposalType
  match_id: string | null
  reason: string
  status: ProposalStatus
  proposed_by: string | null
  decided_by: string | null
  decided_at: string | null
  result: Record<string, unknown> | null
  created_at: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
}

export interface ToolCallInfo {
  name: string
  arguments: Record<string, unknown>
  ok: boolean
}

export interface ChatResponse {
  reply: string
  tool_calls: ToolCallInfo[]
  proposals: Proposal[]
  model: string
}

export type ActorType = 'user' | 'system' | 'ai'

export interface AuditEntry {
  id: string
  actor_type: ActorType
  actor_id: string | null
  action: string
  entity_type: string
  entity_id: string | null
  before: Record<string, unknown> | null
  after: Record<string, unknown> | null
  created_at: string
}

export interface ConnectionCreate {
  label: string
  environment: 'sandbox' | 'live'
  client_id: string
  client_secret: string
  webhook_id: string | null
}