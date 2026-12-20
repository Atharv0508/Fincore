import type { ReactNode } from 'react'

export function FullPage({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-paper p-4 text-center text-muted">
      <div className="max-w-md space-y-3">{children}</div>
    </div>
  )
}

export function ErrorBox({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return (
    <div
      role="alert"
      className="rounded border border-stamp/40 bg-[#F6DDD7] p-4 text-sm text-stamp"
    >
      <p>{error.message}</p>
      {onRetry && (
        <button onClick={onRetry} className="mt-2 font-semibold underline">
          Try again
        </button>
      )}
    </div>
  )
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="rounded border border-[#1E5B3A]/30 bg-[#DDEBDD] p-3 text-sm text-[#1E5B3A]">
      {children}
    </div>
  )
}