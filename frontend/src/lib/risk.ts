import type { Checkpoint, LevelKey } from '../types'

export const LEVELS: { key: LevelKey; label: string; color: string }[] = [
  { key: 'low', label: 'Low', color: '#2e7d32' },
  { key: 'moderate', label: 'Moderate', color: '#f2c200' },
  { key: 'high', label: 'High', color: '#ef6c00' },
  { key: 'severe', label: 'Severe', color: '#c62828' },
  { key: 'no_travel', label: 'No Travel', color: '#4a148c' },
]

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
