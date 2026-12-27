/** How many data points shape each pixel. */
export const NEIGHBOURS = 6

export interface Weights {
  indices: Uint16Array
  weights: Float32Array
}

/**
 * Inverse distance weights from the nearest data points to each target. The weight
 * falls to zero at the next point out, so the surface has no seams.
 */
export function interpolationWeights(targets: Float32Array, points: Float32Array): Weights {
  const targetCount = targets.length / 2
  const pointCount = points.length / 2
  const indices = new Uint16Array(targetCount * NEIGHBOURS)
  const weights = new Float32Array(targetCount * NEIGHBOURS)
  const nearest = new Int32Array(NEIGHBOURS + 1)
  const squared = new Float64Array(NEIGHBOURS + 1)

  for (let target = 0; target < targetCount; target += 1) {
    const x = targets[target * 2]
    const y = targets[target * 2 + 1]
    let found = 0
    for (let point = 0; point < pointCount; point += 1) {
      const dx = points[point * 2] - x
      const dy = points[point * 2 + 1] - y
      const distance = dx * dx + dy * dy
      if (found === squared.length && distance >= squared[found - 1]) continue
      let slot = found < squared.length ? found++ : found - 1
      while (slot > 0 && squared[slot - 1] > distance) {
        squared[slot] = squared[slot - 1]
        nearest[slot] = nearest[slot - 1]
        slot -= 1
      }
      squared[slot] = distance
      nearest[slot] = point
    }

    const used = Math.min(found, NEIGHBOURS)
    const reach =
      found > NEIGHBOURS ? Math.sqrt(squared[NEIGHBOURS]) : Math.sqrt(squared[found - 1]) * 1.5
    const offset = target * NEIGHBOURS
    for (let slot = 0; slot < used; slot += 1) {
      const distance = Math.sqrt(squared[slot])
      indices[offset + slot] = nearest[slot]
      if (distance < 1e-6) {
        weights.fill(0, offset, offset + NEIGHBOURS)
        weights[offset + slot] = 1
        break
      }
      // The floor keeps a point that ties with the reach from dropping to nothing.
      weights[offset + slot] = Math.max((reach - distance) / (reach * distance), 1e-6) ** 2
    }
  }
  return { indices, weights }
}

/** Missing values are left out. A target with none left is NaN, not zero. */
export function interpolate({ indices, weights }: Weights, values: Float32Array, out: Float32Array) {
  for (let target = 0; target < out.length; target += 1) {
    let sum = 0
    let total = 0
    const offset = target * NEIGHBOURS
    for (let slot = offset; slot < offset + NEIGHBOURS; slot += 1) {
      const value = values[indices[slot]]
      if (weights[slot] === 0 || Number.isNaN(value)) continue
      sum += weights[slot] * value
      total += weights[slot]
    }
    out[target] = total ? sum / total : NaN
  }
}
