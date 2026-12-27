import { expect, test } from 'vitest'

import { interpolate, interpolationWeights } from './interpolate'

// Ten points in a row, holding their own position times ten.
const points = new Float32Array(Array.from({ length: 10 }, (_, i) => [i, 0]).flat())
const values = new Float32Array(Array.from({ length: 10 }, (_, i) => i * 10))

function valueAt(x: number, y: number, data = values): number {
  const out = new Float32Array(1)
  interpolate(interpolationWeights(new Float32Array([x, y]), points), data, out)
  return out[0]
}

test('returns the exact value at a data point', () => {
  expect(valueAt(3, 0)).toBe(30)
  expect(valueAt(9, 0)).toBe(90)
})

test('stays between the neighbouring values elsewhere', () => {
  expect(valueAt(4.5, 0)).toBeGreaterThan(40)
  expect(valueAt(4.5, 0)).toBeLessThan(50)
})

test('leaves out missing values and never invents zero', () => {
  const some = values.map((value, i) => (i === 3 ? NaN : value))
  const none = values.map(() => NaN)

  expect(valueAt(3.1, 0, some)).toBeGreaterThan(0)
  expect(valueAt(3, 0, none)).toBeNaN()
})
