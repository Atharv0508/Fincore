import type { ActorType, MatchStatus, ProposalStatus, ProposalType, Tone } from './types'

export const ACTION_LABELS: Record<ProposalType, string> = {
  confirm_match: 'Confirm match',
  reject_match: 'Reject match',
  run_sync: 'Sync from PayPal',
  run_reconcile: 'Run reconciliation',
}

export const MATCH_TONE: Record<MatchStatus, Tone> = {
  suggested: 'amber',
  confirmed: 'green',
  rejected: 'slate',
}

export const PROPOSAL_TONE: Record<ProposalStatus, Tone> = {
  pending: 'amber',
  approved: 'green',
  rejected: 'slate',
  failed: 'red',
}

export const ACTOR_TONE: Record<ActorType, Tone> = {
  user: 'blue',
  system: 'slate',
  ai: 'amber',
}