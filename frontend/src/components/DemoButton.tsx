import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { useAuth } from '../auth/context'
import { ApiError } from '../lib/api'

export function DemoButton({ className, onError }: { className: string; onError?: (m: string) => void }) {
  const { loginDemo } = useAuth()
  const navigate = useNavigate()
  const [busy, setBusy] = useState(false)

  async function start() {
    setBusy(true)
    try {
      await loginDemo()
      navigate('/app')
    } catch (e) {
      onError?.(e instanceof ApiError ? e.message : 'Could not start the demo.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <button type="button" onClick={() => void start()} disabled={busy} className={className}>
      {busy ? 'Loading demo…' : 'Try the demo'}
    </button>
  )
}