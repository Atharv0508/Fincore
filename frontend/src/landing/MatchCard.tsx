import { useState } from 'react'

import StatusBadge from '../components/StatusBadge'

function Check({ ok, children }: { ok: boolean; children: string }) {
  return (
    <span className={ok ? 'text-emerald-800' : 'text-amber-800'}>
      <span aria-hidden="true">{ok ? '✓' : '≠'}</span> {children}
    </span>
  )
}

export default function MatchCard() {
  const [confirmed, setConfirmed] = useState(false)

  return (
    <figure className="w-full rounded-md border border-rule bg-sheet shadow-[6px_6px_0_0_var(--color-rule)]">
      <figcaption className="flex items-center justify-between border-b border-rule px-5 py-3 text-sm">
        <span className="font-semibold">Match to review</span>
        <span className="text-muted">Sample data</span>
      </figcaption>

      <div className="grid grid-cols-2 gap-px bg-rule">
        <div className="space-y-1 bg-sheet p-5">
          <p className="text-sm font-medium text-muted">Invoice</p>
          <p className="font-display text-lg font-bold">INV-0042</p>
          <p className="text-sm">Priya Nair</p>
          <p className="break-all text-sm text-muted">priya@studio-nair.in</p>
          <p className="pt-2 font-display text-2xl font-bold tabular-nums">$240.00</p>
          <div className="pt-1">
            <StatusBadge status={confirmed ? 'paid' : 'exception'} />
          </div>
        </div>
        <div className="space-y-1 bg-sheet p-5">
          <p className="text-sm font-medium text-muted">Payment</p>
          <p className="font-display text-lg font-bold">7XH41927AB</p>
          <p className="text-sm">Received Dec 3</p>
          <p className="break-all text-sm text-muted">p.nair.work@gmail.com</p>
          <p className="pt-2 font-display text-2xl font-bold tabular-nums">$240.00</p>
        </div>
      </div>

      <div className="space-y-3 border-t border-rule px-5 py-4">
        <p className="flex flex-wrap gap-x-5 gap-y-1 text-sm">
          <Check ok>Amount equal</Check>
          <Check ok={false}>Email differs</Check>
          <Check ok>Date in window</Check>
        </p>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p aria-live="polite" className="text-sm text-muted">
            {confirmed
              ? 'Confirmed. The invoice is now marked paid.'
              : 'The payer email is different, so FinCore asks you first.'}
          </p>
          <button
            type="button"
            onClick={() => setConfirmed((value) => !value)}
            className={
              confirmed
                ? 'rounded-md border border-ink/25 px-4 py-2 text-sm font-medium hover:bg-ink/5'
                : 'rounded-md bg-brand px-4 py-2 text-sm font-medium text-white hover:bg-brand-dark'
            }
          >
            {confirmed ? 'Undo match' : 'Confirm match'}
          </button>
        </div>
      </div>
    </figure>
  )
}