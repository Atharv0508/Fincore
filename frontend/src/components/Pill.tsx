import type { ReactNode } from 'react'

import type { Tone } from '../lib/types'

const TONES: Record<Tone, string> = {
  green: 'bg-[#DDEBDD] text-[#1E5B3A] ring-[#1E5B3A]/30',
  amber: 'bg-[#F6EBCB] text-[#7A5A0B] ring-[#7A5A0B]/30',
  slate: 'bg-paper text-muted ring-rule',
  red: 'bg-[#F6DDD7] text-stamp ring-stamp/30',
  blue: 'bg-[#DCE3F7] text-brand-dark ring-brand/30',
}

export default function Pill({ tone, children }: { tone: Tone; children: ReactNode }) {
  return (
    <span
      className={`inline-flex rounded-sm px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ring-1 ring-inset ${TONES[tone]}`}
    >
      {children}
    </span>
  )
}