import { Link, useParams } from 'react-router-dom'

import { btnPrimary, btnSecondary, td, tdR, th, thR } from '../components/styles'
import { ErrorBox, Notice } from '../components/ui'
import { dateTime, money } from '../lib/format'
import { useReconcile, useSummary, useSync } from '../lib/queries'
import type { ReconStatus } from '../lib/types'

const STATUS_CARDS: { status: ReconStatus; label: string; tone: string }[] = [
  { status: 'paid', label: 'Paid', tone: 'text-emerald-700' },
  { status: 'partial', label: 'Partial', tone: 'text-amber-700' },
  { status: 'unpaid', label: 'Unpaid', tone: 'text-slate-700' },
  { status: 'exception', label: 'Exceptions', tone: 'text-red-700' },
  { status: 'refunded', label: 'Refunded', tone: 'text-violet-700' },
]

export default function Dashboard() {
  const { connectionId = '' } = useParams()
  const summary = useSummary(connectionId)
  const sync = useSync(connectionId)
  const reconcile = useReconcile(connectionId)
  const busy = sync.isPending || reconcile.isPending

  if (summary.isPending) return <p className="text-slate-500">Loading…</p>
  if (summary.error) {
    return <ErrorBox error={summary.error} onRetry={() => void summary.refetch()} />
  }
  const s = summary.data
  const base = `/c/${connectionId}`

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Overview</h1>
          <p className="text-sm text-slate-500">
            Last synced: {s.last_synced_at ? dateTime(s.last_synced_at) : 'never'}
          </p>
        </div>
        <div className="flex gap-2">
          <button className={btnSecondary} disabled={busy} onClick={() => sync.mutate()}>
            {sync.isPending ? 'Syncing…' : 'Sync from PayPal'}
          </button>
          <button className={btnPrimary} disabled={busy} onClick={() => reconcile.mutate()}>
            {reconcile.isPending ? 'Reconciling…' : 'Reconcile'}
          </button>
        </div>
      </div>

      {sync.isSuccess && (
        <Notice>
          Synced {sync.data.invoices} invoices, {sync.data.payments} payments and{' '}
          {sync.data.refunds} refunds.
        </Notice>
      )}
      {reconcile.isSuccess && (
        <Notice>
          Reconciled: {reconcile.data.auto_confirmed} auto-confirmed, {reconcile.data.suggested}{' '}
          suggested, {reconcile.data.status_changes} status changes.
        </Notice>
      )}
      {sync.error && <ErrorBox error={sync.error} />}
      {reconcile.error && <ErrorBox error={reconcile.error} />}
      {s.unlinked_refunds > 0 && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
          {s.unlinked_refunds} refund(s) could not be linked to an original payment (it may not be
          synced yet), so they are not included in the totals.
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        {STATUS_CARDS.map((card) => (
          <Link
            key={card.status}
            to={`${base}/invoices?status=${card.status}`}
            className="rounded-xl border border-slate-200 bg-white p-4 hover:border-slate-400"
          >
            <p className="text-sm text-slate-500">{card.label}</p>
            <p className={`mt-1 text-3xl font-semibold ${card.tone}`}>
              {s.invoices_by_status[card.status] ?? 0}
            </p>
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-3">
        <Link
          to={`${base}/review`}
          className="rounded-xl border border-slate-200 bg-white p-4 hover:border-slate-400"
        >
          <p className="text-sm text-slate-500">Matches awaiting review</p>
          <p className="mt-1 text-3xl font-semibold text-slate-900">{s.pending_suggestions}</p>
        </Link>
        <Link
          to={`${base}/payments?match_state=unmatched`}
          className="rounded-xl border border-slate-200 bg-white p-4 hover:border-slate-400"
        >
          <p className="text-sm text-slate-500">Unmatched payments</p>
          <p className="mt-1 text-3xl font-semibold text-slate-900">{s.unmatched_payments}</p>
        </Link>
      </div>

      <section>
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Totals by currency
        </h2>
        {s.totals.length === 0 ? (
          <p className="text-sm text-slate-500">No data yet. Run a sync, then reconcile.</p>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
                <tr>
                  <th className={th}>Currency</th>
                  <th className={thR}>Invoiced</th>
                  <th className={thR}>Outstanding</th>
                  <th className={thR}>Collected</th>
                  <th className={thR}>Refunded</th>
                  <th className={thR}>Fees</th>
                  <th className={thR}>Net</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {s.totals.map((t) => (
                  <tr key={t.currency}>
                    <td className={`${td} font-medium`}>{t.currency}</td>
                    <td className={tdR}>{money(t.invoiced, t.currency)}</td>
                    <td className={tdR}>{money(t.outstanding, t.currency)}</td>
                    <td className={tdR}>{money(t.collected_gross, t.currency)}</td>
                    <td className={tdR}>{money(t.refunded, t.currency)}</td>
                    <td className={tdR}>{money(t.fees, t.currency)}</td>
                    <td className={tdR}>{money(t.collected_net, t.currency)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}