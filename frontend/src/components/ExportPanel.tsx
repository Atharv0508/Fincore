import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'

import { api } from '../lib/api'
import { useMe } from '../lib/queries'
import { btnPrimary, inputCls } from './styles'
import { ErrorBox } from './ui'

export function ExportPanel({ connectionId }: { connectionId: string }) {
  const { data: me } = useMe()
  const [kind, setKind] = useState('invoices')
  const [format, setFormat] = useState('both')
  const send = useMutation({
    mutationFn: () =>
      api<{ sent_to: string }>(`/connections/${connectionId}/export`, {
        method: 'POST',
        body: { kind, format },
      }),
  })
  const demo = me?.is_demo === true

  return (
    <section>
      <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">
        Email me a report
      </h2>
      <div className="flex flex-wrap items-center gap-2 rounded border border-rule bg-sheet p-3">
        <select
          aria-label="Report"
          className={inputCls}
          value={kind}
          onChange={(e) => setKind(e.target.value)}
        >
          <option value="invoices">All invoices</option>
          <option value="payments">All payments</option>
          <option value="exceptions">Exceptions and unmatched</option>
        </select>
        <select
          aria-label="Format"
          className={inputCls}
          value={format}
          onChange={(e) => setFormat(e.target.value)}
        >
          <option value="both">CSV + PDF</option>
          <option value="csv">CSV</option>
          <option value="pdf">PDF</option>
        </select>
        <button
          className={btnPrimary}
          disabled={send.isPending || demo}
          onClick={() => send.mutate()}
        >
          {send.isPending ? 'Sending…' : 'Email report'}
        </button>
        <p className="text-xs text-muted">
          {demo
            ? 'Reports are disabled in the demo. Create a free account to try them.'
            : `Sent to ${me?.email ?? 'your email'}.`}
        </p>
      </div>
      {send.isSuccess && (
        <p className="mt-2 text-sm text-[#1E5B3A]">
          Sent to {send.data.sent_to}. It should arrive within a minute.
        </p>
      )}
      {send.error && (
        <div className="mt-2">
          <ErrorBox error={send.error} />
        </div>
      )}
    </section>
  )
}