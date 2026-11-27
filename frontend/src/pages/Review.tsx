import { useParams } from 'react-router-dom'

import Pagination from '../components/Pagination'
import Pill from '../components/Pill'
import { btnDanger, btnPrimary } from '../components/styles'
import { ErrorBox } from '../components/ui'
import { money, shortDate } from '../lib/format'
import { MATCH_TONE } from '../lib/labels'
import { useConfirmMatch, useMatches, useRejectMatch } from '../lib/queries'
import type { Match } from '../lib/types'
import { parseOffset, useUrlState } from '../lib/useUrlState'

const PAGE_SIZE = 10
const STATUSES = ['suggested', 'confirmed', 'rejected']

function Check({ ok, label }: { ok: boolean; label: string }) {
  return (
    <span className={ok ? 'text-emerald-700' : 'text-amber-700'}>
      {ok ? '✓' : '≠'} {label}
    </span>
  )
}

function MatchCard({
  match,
  busy,
  running,
  onConfirm,
  onReject,
}: {
  match: Match
  busy: boolean
  running: 'confirm' | 'reject' | null
  onConfirm: () => void
  onReject: () => void
}) {
  const { invoice, payment } = match
  const amountSame =
    payment !== null &&
    Number(payment.gross_amount).toFixed(2) === Number(invoice.amount).toFixed(2)
  const emailSame =
    payment !== null &&
    !!invoice.customer_email &&
    !!payment.payer_email &&
    invoice.customer_email.toLowerCase() === payment.payer_email.toLowerCase()

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Pill tone={MATCH_TONE[match.status]}>{match.status}</Pill>
        <span className="text-slate-500">
          {match.match_type} · confidence {Math.round(Number(match.confidence) * 100)}%
        </span>
        {payment && (
          <span className="ml-auto flex gap-3 text-xs">
            <Check ok={amountSame} label="Amount" />
            <Check ok={emailSame} label="Email" />
          </span>
        )}
      </div>
      {match.reason && <p className="mt-1 text-xs text-slate-500">{match.reason}</p>}

      <div className="mt-3 grid gap-4 sm:grid-cols-2">
        <div>
          <p className="text-xs font-semibold uppercase text-slate-500">Invoice</p>
          <p className="font-medium text-slate-900">{invoice.invoice_number ?? '—'}</p>
          <p className="text-sm text-slate-700">{invoice.customer_name ?? '—'}</p>
          <p className="text-xs text-slate-500">{invoice.customer_email ?? '—'}</p>
          <p className="mt-1 text-sm tabular-nums">{money(invoice.amount, invoice.currency)}</p>
          <p className="text-xs text-slate-500">Issued {shortDate(invoice.issued_at)}</p>
        </div>
        <div>
          <p className="text-xs font-semibold uppercase text-slate-500">Payment</p>
          {payment ? (
            <>
              <p className="font-mono text-xs text-slate-900">{payment.external_id}</p>
              <p className="text-xs text-slate-500">{payment.payer_email ?? '—'}</p>
              <p className="mt-1 text-sm tabular-nums">
                {money(payment.gross_amount, payment.currency)}
              </p>
              <p className="text-xs text-slate-500">Paid {shortDate(payment.paid_at)}</p>
            </>
          ) : (
            <p className="text-sm text-slate-500">No payment attached</p>
          )}
        </div>
      </div>

      {match.status !== 'rejected' && (
        <div className="mt-4 flex gap-2">
          {match.status === 'suggested' && (
            <button className={btnPrimary} disabled={busy} onClick={onConfirm}>
              {running === 'confirm' ? 'Confirming…' : 'Confirm match'}
            </button>
          )}
          <button
            className={btnDanger}
            disabled={busy}
            onClick={() => {
              if (match.status === 'confirmed' && !window.confirm('Undo this confirmed match?')) {
                return
              }
              onReject()
            }}
          >
            {running === 'reject'
              ? 'Working…'
              : match.status === 'confirmed'
                ? 'Undo match'
                : 'Reject'}
          </button>
        </div>
      )}
    </div>
  )
}

export default function Review() {
  const { connectionId = '' } = useParams()
  const { params, update } = useUrlState()
  const rawStatus = params.get('status') ?? 'suggested'
  const status = STATUSES.includes(rawStatus) ? rawStatus : 'suggested'
  const offset = parseOffset(params.get('offset'))

  const matches = useMatches(connectionId, { status, limit: PAGE_SIZE, offset })
  const confirm = useConfirmMatch(connectionId)
  const reject = useRejectMatch(connectionId)
  const busy = confirm.isPending || reject.isPending

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Match review</h1>
        <p className="text-sm text-slate-500">
          Suggested matches need a human decision before they count as payments.
        </p>
      </div>

      <div className="flex gap-1">
        {STATUSES.map((s) => (
          <button
            key={s}
            onClick={() => update({ status: s === 'suggested' ? '' : s, offset: '' })}
            className={`rounded-lg px-3 py-2 text-sm font-medium capitalize ${
              s === status ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      {confirm.error && <ErrorBox error={confirm.error} />}
      {reject.error && <ErrorBox error={reject.error} />}
      {matches.error && <ErrorBox error={matches.error} onRetry={() => void matches.refetch()} />}
      {matches.isPending && <p className="text-slate-500">Loading…</p>}

      {matches.data && (
        <div className="space-y-3">
          {matches.data.items.map((m) => (
            <MatchCard
              key={m.id}
              match={m}
              busy={busy}
              running={
                confirm.isPending && confirm.variables === m.id
                  ? 'confirm'
                  : reject.isPending && reject.variables === m.id
                    ? 'reject'
                    : null
              }
              onConfirm={() => confirm.mutate(m.id)}
              onReject={() => reject.mutate(m.id)}
            />
          ))}
          {matches.data.items.length === 0 && (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-slate-500">
              {offset > 0 ? (
                <button className="underline" onClick={() => update({ offset: '' })}>
                  Back to first page
                </button>
              ) : status === 'suggested' ? (
                'Nothing to review. 🎉'
              ) : (
                `No ${status} matches.`
              )}
            </div>
          )}
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <Pagination
              total={matches.data.total}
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