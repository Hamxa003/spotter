import { expect, test } from 'vitest'

import type { Heatmap } from '../types'
import { buildCorridor, paintCorridor } from './corridor'

const hours = [0, 1]
const data: Heatmap = {
  hours,
  points: [[-99, 40]],
  wind: [[10, 60]],
  rain: [[0, null]],
  snow: [[0, 0]],
}
const corridor = buildCorridor(
  [
    [
      [-100, 40],
      [-98, 40],
    ],
  ],
  data,
)

function colourAt(lon: number, variable: 'wind' | 'rain', hour: number): number {
  const image = new Uint32Array(corridor.width * corridor.height)
  paintCorridor(corridor, variable, hour, image)
  const [[west], [east]] = corridor.coordinates
  const column = Math.floor(((lon - west) / (east - west)) * corridor.width)
  return image[Math.floor(corridor.height / 2) * corridor.width + column]
}

test('colours the corridor by the band of the chosen hour', () => {
  // Stored as alpha, blue, green, red.
  expect((colourAt(-99, 'wind', 0) & 0xffffff).toString(16)).toBe('327d2e')
  expect((colourAt(-99, 'wind', 1) & 0xffffff).toString(16)).toBe('8c144a')
})

test('leaves the map clear where there is no forecast', () => {
  expect(colourAt(-99, 'rain', 1)).toBe(0)
})
