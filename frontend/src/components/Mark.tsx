export function Mark({ size = 24 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 22 22" aria-hidden="true">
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