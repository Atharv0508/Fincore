import { useParams, useSearchParams } from 'react-router-dom'

import Pagination from '../components/Pagination'
import { inputCls, td, tdR, th, thR } from '../components/styles'
import { ErrorBox } from '../components/ui'
import { money, shortDate } from '../lib/format'
import { usePayments } from '../lib/queries'

const PAGE_SIZE = 20
const STATES = ['confirmed', 'suggested', 'unmatched']

export default function Payments() {
  const { connectionId = '' } = useParams()
  const [params, setParams] = useSearchParams()

  const rawState = params.get('match_state') ?? ''
  const matchState = STATES.includes(rawState) ? rawState : ''
  const offset = Math.max(0, Number.parseInt(params.get('offset') ?? '0', 10) || 0)

  const payments = usePayments(connectionId, {
    match_state: matchState || undefined,
    limit: PAGE_SIZE,
    offset,
  })

  function update(next: Record<string, string>) {
    const p = new URLSearchParams(params)
    for (const [key, value] of Object.entries(next)) {
      if (value) p.set(key, value)
      else p.delete(key)
    }
    setParams(p, { replace: true })
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="font-display text-2xl font-extrabold text-ink">Payments</h1>
        {payments.data && (
          <p className="text-sm text-muted tabular-nums">{payments.data.total} total</p>
        )}
      </div>

      <select
        aria-label="Match state filter"
        className={inputCls}
        value={matchState}
        onChange={(e) => update({ match_state: e.target.value, offset: '' })}
      >
        <option value="">All payments</option>
        <option value="confirmed">Matched</option>
        <option value="suggested">Match awaiting review</option>
        <option value="unmatched">Unmatched</option>
      </select>

      {payments.error && <ErrorBox error={payments.error} onRetry={() => void payments.refetch()} />}
      {payments.isPending && <p className="text-muted">Loading…</p>}

      {payments.data && (
        <div className="overflow-x-auto rounded border border-rule bg-sheet">
          <table className="min-w-full text-sm text-ink">
            <thead className="border-b border-rule bg-paper text-left">
              <tr>
                <th className={th}>Transaction</th>
                <th className={th}>Payer</th>
                <th className={thR}>Gross</th>
                <th className={thR}>Fee</th>
                <th className={thR}>Net</th>
                <th className={th}>Paid</th>
                <th className={th}>Invoice</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule">
              {payments.data.items.map((p) => (
                <tr key={p.id} className="hover:bg-paper/60">
                  <td className={`${td} font-mono text-xs`}>{p.external_id}</td>
                  <td className={td}>{p.payer_email ?? '—'}</td>
                  <td className={tdR}>{money(p.gross_amount, p.currency)}</td>
                  <td className={`${tdR} text-muted`}>{money(p.fee_amount, p.currency)}</td>
                  <td className={`${tdR} font-semibold`}>{money(p.net_amount, p.currency)}</td>
                  <td className={td}>{shortDate(p.paid_at)}</td>
                  <td className={td}>
                    {p.invoice_id ? (
                      <span className="inline-flex rounded-sm bg-[#DDEBDD] px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-[#1E5B3A] ring-1 ring-inset ring-[#1E5B3A]/30">
                        Matched
                      </span>
                    ) : (
                      <span className="inline-flex rounded-sm bg-[#F6DDD7] px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-stamp ring-1 ring-inset ring-stamp/30">
                        Unmatched
                      </span>
                    )}
                  </td>
                </tr>
              ))}
              {payments.data.items.length === 0 && (
                <tr>
                  <td className="px-4 py-8 text-center text-muted" colSpan={7}>
                    No payments match.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          <Pagination
            total={payments.data.total}
            limit={PAGE_SIZE}
            offset={offset}
            onChange={(next) => update({ offset: next ? String(next) : '' })}
          />
        </div>
      )}
    </div>
  )
}