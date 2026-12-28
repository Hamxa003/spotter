import type { Heatmap, Route, WeatherVariable } from '../types'
import { cumulativeDistances, pointAt, type Point } from './geometry'
import { interpolate, interpolationWeights } from './interpolate'
import { LEVELS } from './risk'
import { cutLine, joinSegments, type Segment } from './segments'
import { bandIndex } from './weatherScale'

const PIECE_MILES = 5

/**
 * Colours a route by the forecast at one hour. The route is measured and weighted
 * once, so that moving the slider only applies the new values.
 */
export function routeWeather(
  route: Route,
  data: Heatmap,
): (variable: WeatherVariable, hour: number) => Segment[] {
  const { geometry, distance_miles } = route
  const distances = cumulativeDistances(geometry)
  const total = distances[distances.length - 1]
  const count = Math.max(Math.ceil(distance_miles / PIECE_MILES), 1)
  const pieces = cutLine(
    geometry,
    distances,
    Array.from({ length: count - 1 }, (_, index) => (total * (index + 1)) / count),
  )

  const shrink = Math.cos((geometry[0][1] * Math.PI) / 180)
  const project = ([lon, lat]: Point) => [lon * shrink, lat]
  const middles = pieces.map((_, index) =>
    pointAt(geometry, distances, (total * (index + 0.5)) / count),
  )
  const weights = interpolationWeights(
    new Float32Array(middles.flatMap(project)),
    new Float32Array(data.points.flatMap(project)),
  )
  const values = new Float32Array(pieces.length)

  return (variable, hour) => {
    interpolate(weights, new Float32Array(data[variable].map((s) => s[hour] ?? NaN)), values)
    return joinSegments(
      pieces,
      Array.from(values, (value) =>
        Number.isNaN(value) ? 'unknown' : LEVELS[bandIndex(variable, value)].key,
      ),
    )
  }
}
