import type { Checkpoint, LevelKey } from '../types'

export const LEVELS: { key: LevelKey; label: string; color: string }[] = [
  { key: 'low', label: 'Low', color: '#1e9e5a' },
  { key: 'moderate', label: 'Moderate', color: '#f5b700' },
  { key: 'high', label: 'High', color: '#f4711f' },
  { key: 'severe', label: 'Severe', color: '#d93025' },
  { key: 'no_travel', label: 'No Travel', color: '#6a1b9a' },
]

export const NO_FORECAST_COLOR = '#9aa4b2'

export function levelOf(key: LevelKey) {
  return LEVELS.find((level) => level.key === key)!
}

export function loadRule({ load_adjusted, level }: Checkpoint): string | null {
  if (!load_adjusted) return null
  if (level === 'no_travel') {
    return 'Raised to No Travel: wind of 45 mph or more with a load over 30,000 lb.'
  }
  return 'Raised to Severe: wind of 35 mph or more with a load over 40,000 lb.'
}
