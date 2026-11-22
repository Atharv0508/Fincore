import { useState } from 'react'
import { GoogleLogin } from '@react-oauth/google'

export default function App() {
  const [token, setToken] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  return (
    <div className="mx-auto max-w-xl space-y-4 p-8">
      <h1 className="text-3xl font-bold">FinCore</h1>
      <GoogleLogin
        onSuccess={async (res) => {
          setError(null)
          const r = await fetch(`${import.meta.env.VITE_API_URL}/auth/google`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ credential: res.credential }),
          })
          if (!r.ok) {
            setError(`Login failed: ${r.status} ${await r.text()}`)
            return
          }
          setToken((await r.json()).access_token)
        }}
        onError={() => setError('Google sign-in failed')}
      />
      {error && <p className="text-red-600">{error}</p>}
      {token && (
        <textarea readOnly value={token} className="h-40 w-full rounded border p-2 text-xs" />
      )}
    </div>
  )
}