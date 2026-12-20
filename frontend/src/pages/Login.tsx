import { GoogleLogin } from '@react-oauth/google'
import { useState, type FormEvent } from 'react'
import { Link, Navigate } from 'react-router-dom'

import { useAuth } from '../auth/context'
import { DemoButton } from '../components/DemoButton'
import { ApiError } from '../lib/api'

const field =
  'w-full rounded border border-rule bg-white px-3 py-2 text-sm text-ink focus:border-brand focus:outline-none'

export default function Login({ mode }: { mode: 'login' | 'signup' }) {
  const { token, login, loginWithPassword, register } = useAuth()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const signup = mode === 'signup'

  if (token) return <Navigate to="/app" replace />

  function describe(e: unknown): string {
    if (e instanceof ApiError) {
      if (e.status === 422) return 'Enter a valid email and a password of at least 8 characters.'
      return e.message
    }
    return 'Something went wrong. Try again.'
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    if (signup && password.length < 8) {
      setError('Password must be at least 8 characters.')
      return
    }
    setBusy(true)
    try {
      if (signup) await register(email.trim(), password, name.trim())
      else await loginWithPassword(email.trim(), password)
    } catch (err) {
      setError(describe(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-paper p-4">
      <div className="w-full max-w-sm space-y-5 rounded border border-rule bg-sheet p-8 shadow-[4px_4px_0_var(--color-rule)]">
        <div>
          <Link to="/" className="font-display text-2xl font-extrabold text-ink">
            FinCore
          </Link>
          <h1 className="mt-3 text-lg font-semibold text-ink">
            {signup ? 'Create your account' : 'Welcome back'}
          </h1>
          <p className="mt-1 text-sm text-muted">AI finance reconciliation for PayPal</p>
        </div>

        <div className="flex justify-center">
          <GoogleLogin
            text={signup ? 'signup_with' : 'signin_with'}
            onSuccess={async (res) => {
              setError(null)
              if (!res.credential) {
                setError('Google did not return a credential')
                return
              }
              try {
                await login(res.credential)
              } catch (err) {
                setError(describe(err))
              }
            }}
            onError={() => setError('Google sign-in failed')}
          />
        </div>

        <div className="flex items-center gap-3 text-xs text-muted">
          <span className="h-px flex-1 bg-rule" />
          or use email
          <span className="h-px flex-1 bg-rule" />
        </div>

        <form onSubmit={onSubmit} className="space-y-3">
          {signup && (
            <label className="block text-sm font-medium text-ink">
              Name
              <input
                className={`${field} mt-1`}
                value={name}
                onChange={(e) => setName(e.target.value)}
                autoComplete="name"
                required
                maxLength={100}
              />
            </label>
          )}
          <label className="block text-sm font-medium text-ink">
            Email
            <input
              className={`${field} mt-1`}
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              required
            />
          </label>
          <label className="block text-sm font-medium text-ink">
            Password
            <input
              className={`${field} mt-1`}
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={signup ? 'new-password' : 'current-password'}
              required
              minLength={signup ? 8 : undefined}
              maxLength={128}
            />
          </label>
          {error && (
            <p role="alert" className="text-sm text-stamp">
              {error}
            </p>
          )}
          <button
            type="submit"
            disabled={busy}
            className="w-full rounded bg-brand px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-dark disabled:opacity-60"
          >
            {busy ? 'Please wait…' : signup ? 'Create account' : 'Sign in'}
          </button>
        </form>

        <DemoButton
          onError={setError}
          className="w-full rounded border border-rule px-4 py-2.5 text-sm font-semibold text-ink hover:bg-paper"
        />

        <p className="text-sm text-muted">
          {signup ? (
            <>
              Already have an account?{' '}
              <Link to="/login" className="font-medium text-brand underline">
                Sign in
              </Link>
            </>
          ) : (
            <>
              New here?{' '}
              <Link to="/signup" className="font-medium text-brand underline">
                Create an account
              </Link>
            </>
          )}
        </p>
      </div>
    </div>
  )
}