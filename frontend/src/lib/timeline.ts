import { formatMiles, formatTime } from './format'
import { cumulativeDistances, pointAt, type Point } from './geometry'
import type { Route } from '../types'

export const LAST_HOUR = 48

export function hourLabel(departureUtc: string, hour: number, timeZone: string): string {
  const moment = new Date(Date.parse(departureUtc) + hour * 3_600_000)
  return formatTime(moment.toISOString(), timeZone)
}

export interface TruckPosition {
  point: Point
  label: string
}

/** Returns a lookup, so the line is measured once and not on every slider move. */
export function truckTracker(route: Route): (hour: number) => TruckPosition {
  const { geometry, checkpoints, distance_miles } = route
  const distances = cumulativeDistances(geometry)
  const scale = distances[distances.length - 1] / distance_miles
  const times = checkpoints.map((checkpoint) => Date.parse(checkpoint.eta_utc))

  return (hour) => {
    const moment = times[0] + hour * 3_600_000
    const next = times.findIndex((time) => time > moment)
    if (next === -1) {
      return { point: geometry[geometry.length - 1], label: 'Truck has arrived' }
    }
    const share = (moment - times[next - 1]) / (times[next] - times[next - 1])
    const from = checkpoints[next - 1].mile
    const mile = from + (checkpoints[next].mile - from) * share
    return {
      point: pointAt(geometry, distances, mile * scale),
      label: `Truck at mile ${mile ? formatMiles(mile).replace(' mi', '') : 0}`,
    }
  }
}
