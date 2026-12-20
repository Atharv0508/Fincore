import { useState, type FormEvent } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'

import Pagination from '../components/Pagination'
import StatusBadge from '../components/StatusBadge'
import { btnPrimary, inputCls, td, tdR, th, thR } from '../components/styles'
import { ErrorBox } from '../components/ui'
import { money, shortDate } from '../lib/format'
import { useInvoices } from '../lib/queries'

const PAGE_SIZE = 20
const STATUSES = ['paid', 'partial', 'unpaid', 'exception', 'refunded']

export default function Invoices() {
  const { connectionId = '' } = useParams()
  const [params, setParams] = useSearchParams()

  const rawStatus = params.get('status') ?? ''
  const status = STATUSES.includes(rawStatus) ? rawStatus : ''
  const search = params.get('q') ?? ''
  const offset = Math.max(0, Number.parseInt(params.get('offset') ?? '0', 10) || 0)
  const [draft, setDraft] = useState(search)

  const invoices = useInvoices(connectionId, {
    recon_status: status || undefined,
    search: search || undefined,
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

  function onSearch(e: FormEvent) {
    e.preventDefault()
    update({ q: draft.trim(), offset: '' })
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="font-display text-2xl font-extrabold text-ink">Invoices</h1>
        {invoices.data && (
          <p className="text-sm text-muted tabular-nums">{invoices.data.total} total</p>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        <select
          aria-label="Status filter"
          className={inputCls}
          value={status}
          onChange={(e) => update({ status: e.target.value, offset: '' })}
        >
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s.charAt(0).toUpperCase() + s.slice(1)}
            </option>
          ))}
        </select>
        <form onSubmit={onSearch} className="flex gap-2">
          <input
            className={inputCls}
            placeholder="Number, name or email"
            aria-label="Search invoices"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            maxLength={100}
          />
          <button className={btnPrimary} type="submit">
            Search
          </button>
        </form>
      </div>

      {invoices.error && <ErrorBox error={invoices.error} onRetry={() => void invoices.refetch()} />}
      {invoices.isPending && <p className="text-muted">Loading…</p>}

      {invoices.data && (
        <div className="overflow-x-auto rounded border border-rule bg-sheet">
          <table className="min-w-full text-sm text-ink">
            <thead className="border-b border-rule bg-paper text-left">
              <tr>
                <th className={th}>Invoice</th>
                <th className={th}>Customer</th>
                <th className={thR}>Amount</th>
                <th className={thR}>Paid</th>
                <th className={th}>Status</th>
                <th className={th}>Issued</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule">
              {invoices.data.items.map((inv) => (
                <tr key={inv.id} className="hover:bg-paper/60">
                  <td className={`${td} font-semibold`}>{inv.invoice_number ?? '—'}</td>
                  <td className={td}>
                    <div>{inv.customer_name ?? '—'}</div>
                    <div className="text-xs text-muted">{inv.customer_email}</div>
                  </td>
                  <td className={tdR}>{money(inv.amount, inv.currency)}</td>
                  <td className={tdR}>{money(inv.paid_amount, inv.currency)}</td>
                  <td className={td}>
                    <StatusBadge status={inv.recon_status} />
                    <div className="mt-1 text-xs text-muted">PayPal: {inv.status}</div>
                  </td>
                  <td className={td}>{shortDate(inv.issued_at)}</td>
                </tr>
              ))}
              {invoices.data.items.length === 0 && (
                <tr>
                  <td className="px-4 py-8 text-center text-muted" colSpan={6}>
                    No invoices match.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          <Pagination
            total={invoices.data.total}
            limit={PAGE_SIZE}
            offset={offset}
            onChange={(next) => update({ offset: next ? String(next) : '' })}
          />
        </div>
      )}
    </div>
  )
}