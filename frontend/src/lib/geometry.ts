export type Point = [number, number]

export function cumulativeDistances(points: Point[]): number[] {
  const distances = [0]
  for (let i = 1; i < points.length; i += 1) {
    distances.push(distances[i - 1] + distance(points[i - 1], points[i]))
  }
  return distances
}

export function between(a: Point, b: Point, fraction: number): Point {
  return [a[0] + (b[0] - a[0]) * fraction, a[1] + (b[1] - a[1]) * fraction]
}

export function pointAt(points: Point[], distances: number[], target: number): Point {
  let low = 1
  let high = points.length - 1
  while (low < high) {
    const middle = (low + high) >> 1
    if (distances[middle] < target) low = middle + 1
    else high = middle
  }
  const length = distances[low] - distances[low - 1]
  const fraction = length ? (target - distances[low - 1]) / length : 0
  return between(points[low - 1], points[low], Math.min(Math.max(fraction, 0), 1))
}

/** Evenly spaced points along a line, keeping both ends. */
export function resample(points: Point[], count: number): Point[] {
  const distances = cumulativeDistances(points)
  const total = distances[distances.length - 1]
  return Array.from({ length: count + 1 }, (_, index) =>
    pointAt(points, distances, (total * index) / count),
  )
}

function distance([lon1, lat1]: Point, [lon2, lat2]: Point): number {
  const radians = Math.PI / 180
  const x = (lon2 - lon1) * radians * Math.cos(((lat1 + lat2) / 2) * radians)
  const y = (lat2 - lat1) * radians
  return Math.hypot(x, y)
}
