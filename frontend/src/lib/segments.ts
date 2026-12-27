import type { LevelKey, Route } from '../types'
import { between, cumulativeDistances, type Point } from './geometry'

export interface Segment {
  level: LevelKey
  points: Point[]
}

/** Splits the route line halfway between checkpoints, matching the miles each one covers. */
export function riskSegments(route: Route): Segment[] {
  const { geometry, checkpoints, distance_miles } = route
  const distances = cumulativeDistances(geometry)
  // The line is measured here only approximately, so checkpoint miles are scaled onto it.
  const scale = distances[distances.length - 1] / distance_miles

  const segments: Segment[] = []
  let points: Point[] = [geometry[0]]
  let next = 1

  checkpoints.forEach((checkpoint, index) => {
    const following = checkpoints[index + 1]
    const end = following
      ? ((checkpoint.mile + following.mile) / 2) * scale
      : distances[distances.length - 1]

    while (next < geometry.length && distances[next] <= end) {
      points.push(geometry[next])
      next += 1
    }
    let boundary = points[points.length - 1]
    if (following && next < geometry.length) {
      const fraction = (end - distances[next - 1]) / (distances[next] - distances[next - 1])
      boundary = between(geometry[next - 1], geometry[next], fraction)
      points.push(boundary)
    }

    const previous = segments[segments.length - 1]
    if (previous?.level === checkpoint.level) {
      previous.points.push(...points.slice(1))
    } else {
      segments.push({ level: checkpoint.level, points })
    }
    points = [boundary]
  })

  return segments
}
