import { useMemo } from 'react'
import { useParams } from 'react-router-dom'

import Pagination from '../components/Pagination'
import Pill from '../components/Pill'
import { btnDanger, btnPrimary } from '../components/styles'
import { ErrorBox } from '../components/ui'
import { money, dateTime } from '../lib/format'
import { ACTION_LABELS, PROPOSAL_TONE } from '../lib/labels'
import { useApproveProposal, useMatches, useProposals, useRejectProposal } from '../lib/queries'
import type { Match, Proposal } from '../lib/types'
import { parseOffset, useUrlState } from '../lib/useUrlState'

const PAGE_SIZE = 20
const STATUSES = ['pending', 'approved', 'rejected', 'failed']

function resultText(result: Record<string, unknown>): string {
  const error = result['error']
  if (typeof error === 'string') return error
  return Object.entries(result)
    .map(([key, value]) => `${key.replace(/_/g, ' ')}: ${String(value)}`)
    .join(', ')
}

function MatchLine({ match }: { match: Match | undefined }) {
  if (!match) return <p className="text-xs text-slate-500">Match details unavailable.</p>
  const pay = match.payment
  return (
    <p className="text-sm text-slate-700">
      Invoice {match.invoice.invoice_number ?? '—'} (
      {money(match.invoice.amount, match.invoice.currency)}) ↔ payment from{' '}
      {pay?.payer_email ?? 'unknown'} ({pay ? money(pay.gross_amount, pay.currency) : '—'})
    </p>
  )
}

export default function Proposals() {
  const { connectionId = '' } = useParams()
  const { params, update } = useUrlState()
  const rawStatus = params.get('status') ?? 'pending'
  const status = STATUSES.includes(rawStatus) ? rawStatus : 'pending'
  const offset = parseOffset(params.get('offset'))

  const proposals = useProposals(connectionId, { status, limit: PAGE_SIZE, offset })
  // Used only to show invoice/payment details next to match proposals.
  const matches = useMatches(connectionId, { limit: 200, offset: 0 })
  const matchById = useMemo(
    () => new Map((matches.data?.items ?? []).map((m) => [m.id, m])),
    [matches.data],
  )

  const approve = useApproveProposal(connectionId)
  const reject = useRejectProposal(connectionId)
  const busy = approve.isPending || reject.isPending

  function renderCard(p: Proposal) {
    return (
      <div key={p.id} className="rounded-xl border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-medium text-slate-900">{ACTION_LABELS[p.action_type]}</span>
          <Pill tone={PROPOSAL_TONE[p.status]}>{p.status}</Pill>
          <span className="ml-auto text-xs text-slate-500">{dateTime(p.created_at)}</span>
        </div>
        {p.match_id && <div className="mt-2">{<MatchLine match={matchById.get(p.match_id)} />}</div>}
        <p className="mt-2 text-sm text-slate-600">Why: {p.reason}</p>
        {p.result && <p className="mt-2 text-xs text-slate-500">Result: {resultText(p.result)}</p>}
        {p.decided_at && (
          <p className="mt-1 text-xs text-slate-500">Decided {dateTime(p.decided_at)}</p>
        )}
        {p.status === 'pending' && (
          <div className="mt-3 flex gap-2">
            <button className={btnPrimary} disabled={busy} onClick={() => approve.mutate(p.id)}>
              {approve.isPending && approve.variables === p.id ? 'Running…' : 'Approve'}
            </button>
            <button className={btnDanger} disabled={busy} onClick={() => reject.mutate(p.id)}>
              {reject.isPending && reject.variables === p.id ? 'Working…' : 'Reject'}
            </button>
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">AI proposals</h1>
        <p className="text-sm text-slate-500">
          The assistant can only suggest actions. Nothing runs until you approve it.
        </p>
      </div>

      <div className="flex gap-1">
        {STATUSES.map((s) => (
          <button
            key={s}
            onClick={() => update({ status: s === 'pending' ? '' : s, offset: '' })}
            className={`rounded-lg px-3 py-2 text-sm font-medium capitalize ${
              s === status ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      {approve.error && <ErrorBox error={approve.error} />}
      {reject.error && <ErrorBox error={reject.error} />}
      {proposals.error && (
        <ErrorBox error={proposals.error} onRetry={() => void proposals.refetch()} />
      )}
      {proposals.isPending && <p className="text-slate-500">Loading…</p>}

      {proposals.data && (
        <div className="space-y-3">
          {proposals.data.items.map(renderCard)}
          {proposals.data.items.length === 0 && (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-slate-500">
              {offset > 0 ? (
                <button className="underline" onClick={() => update({ offset: '' })}>
                  Back to first page
                </button>
              ) : (
                `No ${status} proposals.`
              )}
            </div>
          )}
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <Pagination
              total={proposals.data.total}
              limit={PAGE_SIZE}
              offset={offset}
              onChange={(next) => update({ offset: next ? String(next) : '' })}
            />
          </div>
        </div>
      )}
    </div>
  )
}