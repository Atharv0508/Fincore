import { useState, type ChangeEvent, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { Mark } from '../components/Mark'
import { btnPrimary, inputCls } from '../components/styles'
import { ErrorBox } from '../components/ui'
import { useCreateConnection } from '../lib/queries'
import type { Connection } from '../lib/types'

interface FormState {
  label: string
  environment: Connection['environment']
  client_id: string
  client_secret: string
  webhook_id: string
}

const EMPTY: FormState = {
  label: '',
  environment: 'sandbox',
  client_id: '',
  client_secret: '',
  webhook_id: '',
}

export default function NewConnection() {
  const navigate = useNavigate()
  const create = useCreateConnection()
  const [form, setForm] = useState<FormState>(EMPTY)

  const field = (name: keyof FormState) => ({
    value: form[name],
    onChange: (e: ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
      setForm((f) => ({ ...f, [name]: e.target.value })),
  })

  function onSubmit(e: FormEvent) {
    e.preventDefault()
    create.mutate(
      {
        label: form.label.trim(),
        environment: form.environment,
        client_id: form.client_id.trim(),
        client_secret: form.client_secret,
        webhook_id: form.webhook_id.trim() || null,
      },
      { onSuccess: (connection) => navigate(`/c/${connection.id}`) },
    )
  }

  const label = 'block text-sm font-medium text-ink'

  return (
    <div className="flex min-h-screen items-center justify-center bg-paper p-4">
      <form
        onSubmit={onSubmit}
        className="w-full max-w-md space-y-4 rounded border border-rule bg-sheet p-8 shadow-[4px_4px_0_var(--color-rule)]"
      >
        <div>
          <div className="flex items-center gap-2 font-display text-lg font-extrabold text-ink">
            <Mark />
            FinCore
          </div>
          <h1 className="mt-3 font-display text-2xl font-extrabold text-ink">Connect PayPal</h1>
          <p className="text-sm text-muted">
            Credentials are checked with PayPal, then stored encrypted.
          </p>
        </div>

        <div className="space-y-1">
          <label className={label} htmlFor="label">
            Label
          </label>
          <input
            id="label"
            className={`${inputCls} w-full`}
            required
            maxLength={100}
            placeholder="My sandbox"
            {...field('label')}
          />
        </div>

        <div className="space-y-1">
          <label className={label} htmlFor="environment">
            Environment
          </label>
          <select id="environment" className={`${inputCls} w-full`} {...field('environment')}>
            <option value="sandbox">Sandbox (testing)</option>
            <option value="live">Live</option>
          </select>
          {form.environment === 'live' && (
            <p className="text-xs text-[#7A5A0B]">
              Live mode reads real money data. Use sandbox while you are developing.
            </p>
          )}
        </div>

        <div className="space-y-1">
          <label className={label} htmlFor="client_id">
            Client ID
          </label>
          <input
            id="client_id"
            className={`${inputCls} w-full font-mono`}
            required
            autoComplete="off"
            {...field('client_id')}
          />
        </div>

        <div className="space-y-1">
          <label className={label} htmlFor="client_secret">
            Client secret
          </label>
          <input
            id="client_secret"
            type="password"
            className={`${inputCls} w-full font-mono`}
            required
            autoComplete="off"
            {...field('client_secret')}
          />
        </div>

        <div className="space-y-1">
          <label className={label} htmlFor="webhook_id">
            Webhook ID <span className="font-normal text-muted">(optional)</span>
          </label>
          <input
            id="webhook_id"
            className={`${inputCls} w-full font-mono`}
            autoComplete="off"
            {...field('webhook_id')}
          />
        </div>

        {create.error && <ErrorBox error={create.error} />}

        <div className="flex items-center gap-3">
          <button className={btnPrimary} type="submit" disabled={create.isPending}>
            {create.isPending ? 'Checking with PayPal…' : 'Connect'}
          </button>
          <Link to="/app" className="text-sm font-medium text-muted underline hover:text-ink">
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}