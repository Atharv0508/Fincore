import { GoogleLogin } from '@react-oauth/google'
import { useState } from 'react'
import { Navigate } from 'react-router-dom'

import { useAuth } from '../auth/context'
import { ApiError } from '../lib/api'

export default function Login() {
  const { token, login } = useAuth()
  const [error, setError] = useState<string | null>(null)

  if (token) return <Navigate to="/app" replace />

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
      <div className="w-full max-w-sm space-y-6 rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">FinCore</h1>
          <p className="mt-1 text-sm text-slate-500">AI finance reconciliation for PayPal</p>
        </div>
        <div className="flex justify-center">
          <GoogleLogin
            onSuccess={async (res) => {
              setError(null)
              if (!res.credential) {
                setError('Google did not return a credential')
                return
              }
              try {
                await login(res.credential)
              } catch (e) {
                setError(e instanceof ApiError ? e.message : 'Sign-in failed')
              }
            }}
            onError={() => setError('Google sign-in failed')}
          />
        </div>
        {error && (
          <p role="alert" className="text-sm text-red-600">
            {error}
          </p>
        )}
      </div>
    </div>
  )
}