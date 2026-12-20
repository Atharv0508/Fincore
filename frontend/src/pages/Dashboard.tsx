import { Link, useParams } from 'react-router-dom'

import { btnPrimary, btnSecondary, td, tdR, th, thR } from '../components/styles'
import { ErrorBox, Notice } from '../components/ui'
import { dateTime, money } from '../lib/format'
import { useReconcile, useSummary, useSync } from '../lib/queries'
import type { ReconStatus } from '../lib/types'
import { ExportPanel } from '../components/ExportPanel'

const STATUS_CARDS: { status: ReconStatus; label: string; tone: string; bar: string }[] = [
  { status: 'paid', label: 'Paid', tone: 'text-[#1E5B3A]', bar: 'bg-[#1E5B3A]' },
  { status: 'partial', label: 'Partial', tone: 'text-[#7A5A0B]', bar: 'bg-[#C99A1B]' },
  { status: 'unpaid', label: 'Unpaid', tone: 'text-ink', bar: 'bg-muted' },
  { status: 'exception', label: 'Exceptions', tone: 'text-stamp', bar: 'bg-stamp' },
  { status: 'refunded', label: 'Refunded', tone: 'text-[#3F3A8C]', bar: 'bg-[#3F3A8C]' },
]

const card =
  'relative block overflow-hidden rounded border border-rule bg-sheet p-4 transition-shadow hover:shadow-[3px_3px_0_var(--color-rule)]'

export default function Dashboard() {
  const { connectionId = '' } = useParams()
  const summary = useSummary(connectionId)
  const sync = useSync(connectionId)
  const reconcile = useReconcile(connectionId)
  const busy = sync.isPending || reconcile.isPending

  if (summary.isPending) return <p className="text-muted">Loading…</p>
  if (summary.error) {
    return <ErrorBox error={summary.error} onRetry={() => void summary.refetch()} />
  }
  const s = summary.data
  const base = `/c/${connectionId}`

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-ink">Overview</h1>
          <p className="text-sm text-muted">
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
        <div className="rounded border border-[#7A5A0B]/30 bg-[#F6EBCB] p-3 text-sm text-[#7A5A0B]">
          {s.unlinked_refunds} refund(s) could not be linked to an original payment (it may not be
          synced yet), so they are not included in the totals.
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        {STATUS_CARDS.map((c) => (
          <Link key={c.status} to={`${base}/invoices?status=${c.status}`} className={card}>
            <span className={`absolute inset-x-0 top-0 h-1 ${c.bar}`} aria-hidden="true" />
            <p className="text-sm text-muted">{c.label}</p>
            <p className={`mt-1 font-display text-4xl font-extrabold tabular-nums ${c.tone}`}>
              {s.invoices_by_status[c.status] ?? 0}
            </p>
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-3">
        <Link to={`${base}/review`} className={card}>
          <p className="text-sm text-muted">Matches awaiting review</p>
          <p className="mt-1 font-display text-4xl font-extrabold tabular-nums text-brand">
            {s.pending_suggestions}
          </p>
        </Link>
        <Link to={`${base}/payments?match_state=unmatched`} className={card}>
          <p className="text-sm text-muted">Unmatched payments</p>
          <p className="mt-1 font-display text-4xl font-extrabold tabular-nums text-ink">
            {s.unmatched_payments}
          </p>
        </Link>
      </div>

      <section>
        <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">
          Totals by currency
        </h2>
        {s.totals.length === 0 ? (
          <p className="text-sm text-muted">No data yet. Run a sync, then reconcile.</p>
        ) : (
          <div className="overflow-x-auto rounded border border-rule bg-sheet">
            <table className="min-w-full text-sm text-ink">
              <thead className="border-b border-rule bg-paper text-left">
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
              <tbody className="divide-y divide-rule">
                {s.totals.map((t) => (
                  <tr key={t.currency}>
                    <td className={`${td} font-semibold`}>{t.currency}</td>
                    <td className={tdR}>{money(t.invoiced, t.currency)}</td>
                    <td className={tdR}>{money(t.outstanding, t.currency)}</td>
                    <td className={tdR}>{money(t.collected_gross, t.currency)}</td>
                    <td className={tdR}>{money(t.refunded, t.currency)}</td>
                    <td className={tdR}>{money(t.fees, t.currency)}</td>
                    <td className={`${tdR} font-semibold`}>{money(t.collected_net, t.currency)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <ExportPanel connectionId={connectionId} />
    </div>
  )
}