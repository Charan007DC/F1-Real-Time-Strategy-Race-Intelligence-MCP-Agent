import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatLapTime(seconds: number | null | undefined): string {
  if (seconds == null || !isFinite(seconds)) return '—'
  const mins = Math.floor(seconds / 60)
  const secs = (seconds % 60).toFixed(3).padStart(6, '0')
  return `${mins}:${secs}`
}

/**
 * formatGap — safely format a gap value that may be a number, string, or null.
 * OpenF1 returns gap_to_leader as a string like "+5.234" OR as a raw number.
 */
export function formatGap(gap: string | number | null | undefined): string {
  if (gap == null) return '—'
  // Coerce to number regardless of whether it arrived as string or number
  const raw = typeof gap === 'number' ? gap : parseFloat(String(gap).replace('+', ''))
  if (!isFinite(raw)) return String(gap) // pass through if unparseable
  return `+${raw.toFixed(3)}s`
}

export function tireColor(compound: string | null | undefined): string {
  if (!compound) return '#888'
  const map: Record<string, string> = {
    SOFT: '#e8002d',
    MEDIUM: '#ffd700',
    HARD: '#f0f0f0',
    INTERMEDIATE: '#39b54a',
    WET: '#0067ff',
  }
  return map[compound.toUpperCase()] ?? '#888'
}

export function tireTextColor(compound: string | null | undefined): string {
  if (!compound) return '#fff'
  const light = ['HARD', 'MEDIUM']
  return light.includes(compound.toUpperCase()) ? '#000' : '#fff'
}

export function confidenceColor(confidence: number | null | undefined): string {
  const n = Number(confidence)
  if (!isFinite(n)) return '#888'
  if (n >= 0.75) return '#00c853'
  if (n >= 0.5) return '#ff8c00'
  return '#ff1744'
}

export function flagColor(flag: string | null | undefined): string {
  if (!flag) return '#888'
  const map: Record<string, string> = {
    GREEN: '#00c853',
    YELLOW: '#ffd700',
    RED: '#ff1744',
    BLUE: '#0066ff',
    CHEQUERED: '#ffffff',
    SAFETY_CAR: '#ff8c00',
    VIRTUAL_SAFETY_CAR: '#ff8c00',
  }
  return map[flag.toUpperCase()] ?? '#888'
}

export function teamColor(teamColour: string | null | undefined): string {
  if (!teamColour) return '#888'
  return teamColour.startsWith('#') ? teamColour : `#${teamColour}`
}

export function truncate(str: string | null | undefined, n: number): string {
  if (!str) return ''
  return str.length > n ? str.slice(0, n - 1) + '…' : str
}

/**
 * safeNum — coerce any value to a finite number, or return fallback.
 * Prevents .toFixed() crashes on strings/null/undefined from API responses.
 */
export function safeNum(v: unknown, fallback = 0): number {
  const n = Number(v)
  return isFinite(n) ? n : fallback
}

/**
 * safeToFixed — safely call toFixed on any value.
 */
export function safeToFixed(v: unknown, decimals = 2, fallback = '—'): string {
  const n = Number(v)
  if (!isFinite(n)) return fallback
  return n.toFixed(decimals)
}
