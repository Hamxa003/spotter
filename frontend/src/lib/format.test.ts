import { expect, test } from 'vitest'

import { formatDuration, formatMiles, formatTime, tomorrowMorning } from './format'

test('formats durations and distances', () => {
  expect(formatDuration(48240)).toBe('13 h 24 min')
  expect(formatDuration(1500)).toBe('25 min')
  expect(formatMiles(1234.4)).toBe('1,234 mi')
  expect(formatMiles(0.4)).toBe('under 1 mi')
})

test("shows a time in the checkpoint's zone", () => {
  expect(formatTime('2027-01-05T14:27:00Z', 'America/Chicago')).toContain('8:27 AM CST')
})

test('defaults the departure to the next morning', () => {
  expect(tomorrowMorning(new Date(2026, 11, 31, 23, 0))).toBe('2027-01-01T08:00')
})
