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
      <h1 className="text-xl font-semibold text-slate-900">Payments</h1>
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
      {payments.isPending && <p className="text-slate-500">Loading…</p>}

      {payments.data && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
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
            <tbody className="divide-y divide-slate-100">
              {payments.data.items.map((p) => (
                <tr key={p.id}>
                  <td className={`${td} font-mono text-xs`}>{p.external_id}</td>
                  <td className={td}>{p.payer_email ?? '—'}</td>
                  <td className={tdR}>{money(p.gross_amount, p.currency)}</td>
                  <td className={tdR}>{money(p.fee_amount, p.currency)}</td>
                  <td className={tdR}>{money(p.net_amount, p.currency)}</td>
                  <td className={td}>{shortDate(p.paid_at)}</td>
                  <td className={td}>{p.invoice_id ? 'Matched' : '—'}</td>
                </tr>
              ))}
              {payments.data.items.length === 0 && (
                <tr>
                  <td className="px-4 py-8 text-center text-slate-500" colSpan={7}>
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