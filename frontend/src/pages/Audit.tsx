import { useParams } from 'react-router-dom'

import Pagination from '../components/Pagination'
import Pill from '../components/Pill'
import { inputCls, td, th } from '../components/styles'
import { ErrorBox } from '../components/ui'
import { dateTime } from '../lib/format'
import { ACTOR_TONE } from '../lib/labels'
import { useAuditLog } from '../lib/queries'
import type { AuditEntry } from '../lib/types'
import { parseOffset, useUrlState } from '../lib/useUrlState'

const PAGE_SIZE = 25
const ENTITY_TYPES = ['invoice', 'match', 'proposal']

function summarize(entry: AuditEntry): string {
  const after = entry.after ?? {}
  const reason = after['reason']
  if (typeof reason === 'string' && reason) return reason
  const next = after['status'] ?? after['recon_status'] ?? after['likely_cause']
  return typeof next === 'string' ? `→ ${next}` : ''
}

export default function Audit() {
  const { connectionId = '' } = useParams()
  const { params, update } = useUrlState()
  const rawType = params.get('entity') ?? ''
  const entityType = ENTITY_TYPES.includes(rawType) ? rawType : ''
  const offset = parseOffset(params.get('offset'))

  const audit = useAuditLog(connectionId, {
    entity_type: entityType || undefined,
    limit: PAGE_SIZE,
    offset,
  })

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Audit log</h1>
        <p className="text-sm text-slate-500">
          Every automatic and human decision, append-only.
        </p>
      </div>

      <select
        aria-label="Entity filter"
        className={inputCls}
        value={entityType}
        onChange={(e) => update({ entity: e.target.value, offset: '' })}
      >
        <option value="">All entities</option>
        {ENTITY_TYPES.map((t) => (
          <option key={t} value={t}>
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </option>
        ))}
      </select>

      {audit.error && <ErrorBox error={audit.error} onRetry={() => void audit.refetch()} />}
      {audit.isPending && <p className="text-slate-500">Loading…</p>}

      {audit.data && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr>
                <th className={th}>When</th>
                <th className={th}>Actor</th>
                <th className={th}>Action</th>
                <th className={th}>Entity</th>
                <th className={th}>Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {audit.data.items.map((e) => (
                <tr key={e.id} className="align-top">
                  <td className={`${td} whitespace-nowrap`}>{dateTime(e.created_at)}</td>
                  <td className={td}>
                    <Pill tone={ACTOR_TONE[e.actor_type]}>{e.actor_type}</Pill>
                  </td>
                  <td className={`${td} font-mono text-xs`}>{e.action}</td>
                  <td className={td}>
                    {e.entity_type}
                    <span className="ml-1 font-mono text-xs text-slate-400">
                      {e.entity_id?.slice(0, 8)}
                    </span>
                  </td>
                  <td className={td}>
                    <div className="text-slate-700">{summarize(e)}</div>
                    {(e.before || e.after) && (
                      <details className="mt-1">
                        <summary className="cursor-pointer text-xs text-slate-500">Raw</summary>
                        <pre className="mt-1 max-w-md overflow-x-auto rounded bg-slate-50 p-2 text-xs">
                          {JSON.stringify({ before: e.before, after: e.after }, null, 2)}
                        </pre>
                      </details>
                    )}
                  </td>
                </tr>
              ))}
              {audit.data.items.length === 0 && (
                <tr>
                  <td className="px-4 py-8 text-center text-slate-500" colSpan={5}>
                    No entries.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          <Pagination
            total={audit.data.total}
            limit={PAGE_SIZE}
            offset={offset}
            onChange={(next) => update({ offset: next ? String(next) : '' })}
          />
        </div>
      )}
    </div>
  )
}