import { useCallback } from 'react'
import { useSearchParams } from 'react-router-dom'

export function useUrlState() {
  const [params, setParams] = useSearchParams()
  const update = useCallback(
    (next: Record<string, string>) => {
      setParams(
        (current) => {
          const p = new URLSearchParams(current)
          for (const [key, value] of Object.entries(next)) {
            if (value) p.set(key, value)
            else p.delete(key)
          }
          return p
        },
        { replace: true },
      )
    },
    [setParams],
  )
  return { params, update }
}

export function parseOffset(value: string | null): number {
  return Math.max(0, Number.parseInt(value ?? '0', 10) || 0)
}