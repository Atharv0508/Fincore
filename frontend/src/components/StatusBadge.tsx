import type { ReconStatus } from '../lib/types'

const STYLES: Record<ReconStatus, string> = {
  paid: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
  partial: 'bg-amber-50 text-amber-700 ring-amber-600/20',
  unpaid: 'bg-slate-100 text-slate-700 ring-slate-500/20',
  exception: 'bg-red-50 text-red-700 ring-red-600/20',
  refunded: 'bg-violet-50 text-violet-700 ring-violet-600/20',
}

export default function StatusBadge({ status }: { status: ReconStatus }) {
  return (
    <span
      className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium capitalize ring-1 ring-inset ${STYLES[status]}`}
    >
      {status}
    </span>
  )
}