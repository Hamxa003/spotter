import { expect, test } from 'vitest'

import type { Checkpoint, Route } from '../types'
import { hourLabel, truckTracker } from './timeline'

test('labels an hour with its local date and time', () => {
  expect(hourLabel('2027-01-05T14:00:00Z', 0, 'America/Chicago')).toBe('Tue, Jan 5, 8:00 AM CST')
  expect(hourLabel('2027-01-05T14:00:00Z', 48, 'America/Chicago')).toBe('Thu, Jan 7, 8:00 AM CST')
})

test('follows a daylight saving change', () => {
  expect(hourLabel('2027-03-14T07:00:00Z', 1, 'America/Chicago')).toBe('Sun, Mar 14, 3:00 AM CDT')
})

test('places the truck between checkpoints and stops it at the destination', () => {
  const at = truckTracker({
    distance_miles: 100,
    geometry: [
      [0, 0],
      [1, 0],
    ],
    checkpoints: [
      { mile: 0, eta_utc: '2027-01-05T14:00:00Z' } as Checkpoint,
      { mile: 100, eta_utc: '2027-01-05T16:00:00Z' } as Checkpoint,
    ],
  } as Route)

  expect(at(1).point[0]).toBeCloseTo(0.5)
  expect(at(1).label).toBe('Truck at mile 50')
  expect(at(2)).toEqual({ point: [1, 0], label: 'Truck has arrived' })
})
