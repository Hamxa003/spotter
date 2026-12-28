import { expect, test } from 'vitest'

import type { Heatmap, Route } from '../types'
import { routeWeather } from './routeWeather'

const ROUTE = {
  distance_miles: 100,
  geometry: [
    [-97, 32],
    [-95, 32],
  ],
} as Route

const DATA: Heatmap = {
  hours: [0, 1],
  points: [
    [-97, 32],
    [-95, 32],
  ],
  wind: [
    [10, null],
    [60, null],
  ],
  rain: [
    [0, 0],
    [0, 0],
  ],
  snow: [
    [0, 0],
    [0, 0],
  ],
}

test('colours each stretch by the weather near it', () => {
  const segments = routeWeather(ROUTE, DATA)('wind', 0)

  expect(segments[0].level).toBe('low')
  expect(segments.at(-1)!.level).toBe('no_travel')
  expect(segments[0].points[0]).toEqual([-97, 32])
  expect(segments.at(-1)!.points.at(-1)).toEqual([-95, 32])
})

test('never shows a missing forecast as low', () => {
  const segments = routeWeather(ROUTE, DATA)('wind', 1)

  expect(segments.map((segment) => segment.level)).toEqual(['unknown'])
})
