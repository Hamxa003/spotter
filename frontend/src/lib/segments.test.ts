import { expect, test } from 'vitest'

import type { Checkpoint, LevelKey, Route } from '../types'
import { riskSegments } from './segments'

function route(levels: [number, LevelKey][]): Route {
  return {
    distance_miles: levels[levels.length - 1][0],
    geometry: [
      [0, 0],
      [1, 0],
      [4, 0],
    ],
    checkpoints: levels.map(([mile, level]) => ({ mile, level }) as Checkpoint),
  } as Route
}

test('changes colour halfway between checkpoints', () => {
  const segments = riskSegments(
    route([
      [0, 'low'],
      [40, 'high'],
    ]),
  )

  expect(segments).toEqual([
    { level: 'low', points: [[0, 0], [1, 0], [2, 0]] },
    { level: 'high', points: [[2, 0], [4, 0]] },
  ])
})

test('joins neighbouring checkpoints with the same level', () => {
  const segments = riskSegments(
    route([
      [0, 'low'],
      [20, 'low'],
      [40, 'low'],
    ]),
  )

  expect(segments).toHaveLength(1)
  expect(segments[0].points[0]).toEqual([0, 0])
  expect(segments[0].points.at(-1)).toEqual([4, 0])
})
