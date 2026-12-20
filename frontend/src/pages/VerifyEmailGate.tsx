import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { useAuth } from '../auth/context'
import { Mark } from '../components/Mark'
import { btnPrimary, btnSecondary } from '../components/styles'
import { api, ApiError } from '../lib/api'

export default function VerifyEmailGate({ email }: { email: string }) {
  const { logout } = useAuth()
  const queryClient = useQueryClient()
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function resend() {
    setBusy(true)
    setError(null)
    setNote(null)
    try {
      await api<void>('/auth/resend-verification', { method: 'POST' })
      setNote('Sent. Check your inbox (and spam folder).')
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not send the email.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-paper p-4">
      <div className="w-full max-w-md space-y-4 rounded border border-rule bg-sheet p-8 shadow-[4px_4px_0_var(--color-rule)]">
        <div className="flex items-center gap-2 font-display text-lg font-extrabold text-ink">
          <Mark />
          FinCore
        </div>
        <h1 className="font-display text-2xl font-extrabold text-ink">Verify your email</h1>
        <p className="text-sm text-muted">
          We sent a link to <span className="font-semibold text-ink">{email}</span>. Open it to
          start using FinCore.
        </p>
        {note && <p className="text-sm text-[#1E5B3A]">{note}</p>}
        {error && (
          <p role="alert" className="text-sm text-stamp">
            {error}
          </p>
        )}
        <div className="flex flex-wrap gap-2">
          <button
            className={btnPrimary}
            onClick={() => void queryClient.invalidateQueries({ queryKey: ['me'] })}
          >
            I’ve verified, continue
          </button>
          <button className={btnSecondary} disabled={busy} onClick={() => void resend()}>
            {busy ? 'Sending…' : 'Resend email'}
          </button>
          <button className="px-2 text-sm text-muted underline" onClick={logout}>
            Sign out
          </button>
        </div>
      </div>
    </div>
  )
}