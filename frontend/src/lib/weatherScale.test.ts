import { expect, test } from 'vitest'

import { bandIndex } from './weatherScale'

test('uses the same band edges as the risk rules', () => {
  expect([24.9, 25, 35, 45, 54.9, 55].map((v) => bandIndex('wind', v))).toEqual([0, 1, 2, 3, 3, 4])
  expect([0.09, 0.1, 0.25, 0.5, 1, 1.01].map((v) => bandIndex('rain', v))).toEqual([0, 1, 2, 3, 3, 4])
  expect([0.4, 0.5, 1, 2, 3, 3.1].map((v) => bandIndex('snow', v))).toEqual([0, 1, 2, 3, 3, 4])
})
