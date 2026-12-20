import { Link } from 'react-router-dom'

import { useAuth } from '../auth/context'
import { DemoButton } from '../components/DemoButton'
import MatchCard from '../landing/MatchCard'

const wrap = 'mx-auto max-w-6xl px-6 sm:pl-20'
const primary =
  'inline-flex items-center rounded-md bg-brand px-5 py-3 text-base font-medium text-white hover:bg-brand-dark'
const quiet =
  'inline-flex items-center rounded-md border border-ink/25 px-5 py-3 text-base font-medium hover:bg-ink/5'

const STEPS = [
  {
    title: 'Sync',
    body: 'Every 15 minutes FinCore reads your invoices, payments and refunds from PayPal.',
  },
  {
    title: 'Match',
    body: 'Each payment is compared with your open invoices on amount, payer email and date.',
  },
  {
    title: 'Confirm',
    body: 'Exact matches are confirmed automatically. Anything uncertain waits for your decision.',
  },
  {
    title: 'Record',
    body: 'Every decision, yours or the system’s, is saved in an append-only audit log.',
  },
]

function Mark() {
  return (
    <svg width="24" height="24" viewBox="0 0 22 22" aria-hidden="true">
      <rect x="1" y="1" width="20" height="20" rx="3" fill="#2340B5" />
      <path d="M5 8h12M5 12h7" stroke="#EDF2EC" strokeWidth="1.5" strokeLinecap="round" />
      <path
        d="m12.5 15 2 2 3.5-4"
        fill="none"
        stroke="#EDF2EC"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function Cta() {
  const { token } = useAuth()
  if (token) {
    return (
      <Link to="/app" className={primary}>
        Open your dashboard
      </Link>
    )
  }
  return (
    <>
      <Link to="/signup" className={primary}>
        Create free account
      </Link>
      <Link to="/login" className={quiet}>
        Sign in
      </Link>
      <DemoButton className={quiet} />
    </>
  )
}

export default function Landing() {
  const { token } = useAuth()

  return (
    <div className="min-h-screen">
      <header className="border-b border-rule">
        <div className={`${wrap} flex items-center justify-between py-4`}>
          <Link to="/" className="flex items-center gap-2 font-display text-xl font-extrabold">
            <Mark />
            FinCore
          </Link>
          <nav className="flex items-center gap-5 text-sm font-medium">
            <a href="#how" className="hidden hover:underline sm:inline">
              How it works
            </a>
            <a href="#assistant" className="hidden hover:underline sm:inline">
              Assistant
            </a>
            {token ? (
              <Link to="/app" className={primary.replace('px-5 py-3 text-base', 'px-4 py-2 text-sm')}>
                Open your dashboard
              </Link>
            ) : (
              <>
                <Link to="/login" className="hover:underline">
                  Sign in
                </Link>
                <Link
                  to="/signup"
                  className={primary.replace('px-5 py-3 text-base', 'px-4 py-2 text-sm')}
                >
                  Sign up
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <section className="ruled relative overflow-hidden border-b border-rule">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 left-4 w-px bg-stamp/40 sm:left-10"
        />
        <div
          className={`${wrap} grid gap-12 py-16 lg:grid-cols-[1fr_27rem] lg:items-center lg:py-24`}
        >
          <div>
            <h1 className="font-display text-4xl font-extrabold leading-[1.05] tracking-tight text-balance sm:text-5xl lg:text-6xl">
              Know which payment paid which invoice.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-relaxed text-muted">
              FinCore connects to your PayPal account, matches every payment to its invoice, and
              shows you the ones that don’t add up. You approve every change.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Cta />
              <a href="#how" className={quiet}>
                See how it works
              </a>
            </div>
            <p className="mt-4 text-sm text-muted">The live demo runs on PayPal sandbox data.</p>
          </div>
          <MatchCard />
        </div>
      </section>

      <section id="how" className={`${wrap} scroll-mt-4 py-16`}>
        <h2 className="font-display text-3xl font-bold tracking-tight">
          How a payment gets matched
        </h2>
        <ol className="mt-8 border-t border-ink/80">
          {STEPS.map((step, index) => (
            <li
              key={step.title}
              className="grid gap-1 border-b border-rule py-5 sm:grid-cols-[4rem_12rem_1fr] sm:gap-6"
            >
              <span className="font-display text-xl font-bold tabular-nums text-brand">
                {index + 1}
              </span>
              <h3 className="font-display text-xl font-bold">{step.title}</h3>
              <p className="max-w-xl text-muted">{step.body}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="assistant" className="scroll-mt-4 border-y border-rule bg-sheet/60">
        <div className={`${wrap} grid gap-10 py-16 lg:grid-cols-2 lg:items-center`}>
          <div>
            <h2 className="font-display text-3xl font-bold tracking-tight text-balance">
              Ask what needs attention. The assistant can’t change anything.
            </h2>
            <p className="mt-4 max-w-md leading-relaxed text-muted">
              It reads your invoices and payments to answer questions. When a fix makes sense, it
              queues a proposal. Nothing runs until you approve it.
            </p>
          </div>
          <div className="rounded-md border border-rule bg-sheet p-5 text-sm shadow-[6px_6px_0_0_var(--color-rule)]">
            <p className="font-medium text-muted">You</p>
            <p className="mt-1">What needs my attention?</p>
            <p className="mt-5 font-medium text-muted">FinCore assistant</p>
            <p className="mt-1 leading-relaxed">
              Invoice INV-0042 ($240.00) has a possible match: a $240.00 payment from
              p.nair.work@gmail.com. The amount is equal, but the email differs from the one on
              the invoice.
            </p>
            <p className="mt-4 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-amber-900">
              Waiting for your approval: Confirm match — amount equal, payer email differs.
            </p>
          </div>
        </div>
      </section>

      <section className={`${wrap} py-16`}>
        <h2 className="font-display text-3xl font-bold tracking-tight">
          See your own invoices reconciled.
        </h2>
        <div className="mt-6 flex flex-wrap items-center gap-4">
          <Cta />
          <p className="text-sm text-muted">Connect a PayPal sandbox account to try it.</p>
        </div>
      </section>

      <footer className="border-t border-rule">
        <div
          className={`${wrap} flex flex-wrap items-center justify-between gap-4 py-8 text-sm text-muted`}
        >
          <p>FinCore only reads your PayPal data.</p>
          <p>Built with FastAPI, PostgreSQL, React and AWS.</p>
        </div>
      </footer>
    </div>
  )
}