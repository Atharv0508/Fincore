import type { ReconStatus } from '../lib/types'

const STYLES: Record<ReconStatus, string> = {
  paid: 'bg-[#DDEBDD] text-[#1E5B3A] ring-[#1E5B3A]/30',
  partial: 'bg-[#F6EBCB] text-[#7A5A0B] ring-[#7A5A0B]/30',
  unpaid: 'bg-paper text-muted ring-rule',
  exception: 'bg-[#F6DDD7] text-stamp ring-stamp/30',
  refunded: 'bg-[#E4E3F4] text-[#3F3A8C] ring-[#3F3A8C]/30',
}

export default function StatusBadge({ status }: { status: ReconStatus }) {
  return (
    <span
      className={`inline-flex rounded-sm px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ring-1 ring-inset ${STYLES[status]}`}
    >
      {status}
    </span>
  )
}