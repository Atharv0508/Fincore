import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'

import { Mark } from '../components/Mark'
import { api, ApiError } from '../lib/api'

export default function VerifyEmail() {
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const queryClient = useQueryClient()
  const [state, setState] = useState<'working' | 'ok' | string>(
    token ? 'working' : 'This link is missing its token.',
  )
  const started = useRef(false)

  useEffect(() => {
    if (!token || started.current) return
    started.current = true
    api<void>('/auth/verify-email', { method: 'POST', body: { token } })
      .then(() => {
        void queryClient.invalidateQueries({ queryKey: ['me'] })
        setState('ok')
      })
      .catch((e: unknown) =>
        setState(e instanceof ApiError ? e.message : 'Could not verify. Try again.'),
      )
  }, [token, queryClient])

  return (
    <div className="flex min-h-screen items-center justify-center bg-paper p-4">
      <div className="w-full max-w-sm space-y-4 rounded border border-rule bg-sheet p-8 text-center shadow-[4px_4px_0_var(--color-rule)]">
        <div className="flex justify-center">
          <Mark size={36} />
        </div>
        {state === 'working' && <p className="text-muted">Verifying…</p>}
        {state === 'ok' && (
          <>
            <h1 className="font-display text-2xl font-extrabold text-ink">Email verified</h1>
            <Link
              to="/app"
              className="inline-block rounded bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-dark"
            >
              Continue to FinCore
            </Link>
          </>
        )}
        {state !== 'working' && state !== 'ok' && (
          <>
            <h1 className="font-display text-xl font-extrabold text-ink">Couldn’t verify</h1>
            <p role="alert" className="text-sm text-stamp">
              {state}
            </p>
            <Link to="/app" className="text-sm font-medium text-brand underline">
              Go to FinCore to request a new link
            </Link>
          </>
        )}
      </div>
    </div>
  )
}