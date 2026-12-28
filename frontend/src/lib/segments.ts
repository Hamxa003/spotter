import type { LevelKey, Route } from '../types'
import { between, cumulativeDistances, type Point } from './geometry'

export type SegmentLevel = LevelKey | 'unknown'

export interface Segment {
  level: SegmentLevel
  points: Point[]
}

/** Splits the route line halfway between checkpoints, matching the miles each one covers. */
export function riskSegments(route: Route): Segment[] {
  const { geometry, checkpoints, distance_miles } = route
  const distances = cumulativeDistances(geometry)
  // The line is measured here only approximately, so checkpoint miles are scaled onto it.
  const scale = distances[distances.length - 1] / distance_miles

  const ends = checkpoints
    .slice(1)
    .map((checkpoint, index) => ((checkpoints[index].mile + checkpoint.mile) / 2) * scale)

  return joinSegments(
    cutLine(geometry, distances, ends),
    checkpoints.map((checkpoint) => checkpoint.level),
  )
}

/** Cuts a line at the given distances, keeping every road vertex. */
export function cutLine(geometry: Point[], distances: number[], ends: number[]): Point[][] {
  const pieces: Point[][] = []
  let points: Point[] = [geometry[0]]
  let next = 1

  for (const end of ends) {
    while (next < geometry.length && distances[next] <= end) {
      points.push(geometry[next])
      next += 1
    }
    let boundary = points[points.length - 1]
    if (next < geometry.length) {
      const fraction = (end - distances[next - 1]) / (distances[next] - distances[next - 1])
      boundary = between(geometry[next - 1], geometry[next], fraction)
      points.push(boundary)
    }
    pieces.push(points)
    points = [boundary]
  }

  pieces.push([...points, ...geometry.slice(next)])
  return pieces
}

/** Joins neighbouring pieces with the same level into one line. */
export function joinSegments(pieces: Point[][], levels: SegmentLevel[]): Segment[] {
  const segments: Segment[] = []
  pieces.forEach((points, index) => {
    const previous = segments[segments.length - 1]
    if (previous && previous.level === levels[index]) {
      previous.points.push(...points.slice(1))
    } else {
      segments.push({ level: levels[index], points: [...points] })
    }
  })
  return segments
}
