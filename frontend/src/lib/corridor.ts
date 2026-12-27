import { resample, type Point } from './geometry'
import { interpolate, interpolationWeights, type Weights } from './interpolate'
import { bandColor, bandIndex } from './weatherScale'
import type { Heatmap, WeatherVariable } from '../types'

const RADIUS_MILES = 30
/** Share of the radius that is fully opaque, the rest fades out. */
const SOLID_SHARE = 0.65
const MILES_PER_DEGREE = 69.17
const MAX_SIDE_PIXELS = 512
const MIN_PIXEL_DEGREES = 0.015
const OPACITY = 150

export interface Corridor {
  width: number
  height: number
  /** Top left, top right, bottom right, bottom left, as a map canvas source expects. */
  coordinates: [Point, Point, Point, Point]
  pixels: Uint32Array
  alpha: Uint8Array
  weights: Weights
  series: Record<WeatherVariable, Float32Array[]>
  buffer: Float32Array
}

// Web Mercator in degree units, so canvas rows are spaced the way the map draws them.
function toY(lat: number): number {
  return (180 / Math.PI) * Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360))
}

function toLat(y: number): number {
  return (360 / Math.PI) * Math.atan(Math.exp((y * Math.PI) / 180)) - 90
}

function radiusAt(lat: number): number {
  return RADIUS_MILES / MILES_PER_DEGREE / Math.cos((lat * Math.PI) / 180)
}

/** Everything that stays the same while the hour changes, computed once per trip. */
export function buildCorridor(routes: Point[][], data: Heatmap): Corridor {
  const all = routes.flat()
  const margin = Math.max(...all.map(([, lat]) => radiusAt(lat)))
  const west = Math.min(...all.map(([lon]) => lon)) - margin
  const east = Math.max(...all.map(([lon]) => lon)) + margin
  const south = Math.min(...all.map(([, lat]) => toY(lat))) - margin
  const north = Math.max(...all.map(([, lat]) => toY(lat))) + margin
  const size = Math.max(Math.max(east - west, north - south) / MAX_SIDE_PIXELS, MIN_PIXEL_DEGREES)
  const width = Math.ceil((east - west) / size)
  const height = Math.ceil((north - south) / size)

  const mask = new Uint8Array(width * height)
  for (const route of routes) {
    stampRoute(mask, width, height, route, (lon, lat) => [
      (lon - west) / size,
      (north - toY(lat)) / size,
      radiusAt(lat) / size,
    ])
  }

  const pixels = new Uint32Array(mask.reduce((count, alpha) => count + (alpha ? 1 : 0), 0))
  const alpha = new Uint8Array(pixels.length)
  const targets = new Float32Array(pixels.length * 2)
  let next = 0
  for (let pixel = 0; pixel < mask.length; pixel += 1) {
    if (!mask[pixel]) continue
    pixels[next] = pixel
    alpha[next] = mask[pixel]
    targets[next * 2] = (pixel % width) + 0.5
    targets[next * 2 + 1] = Math.floor(pixel / width) + 0.5
    next += 1
  }
  const points = new Float32Array(
    data.points.flatMap(([lon, lat]) => [(lon - west) / size, (north - toY(lat)) / size]),
  )

  const right = west + width * size
  const bottom = toLat(north - height * size)
  const top = toLat(north)
  return {
    width,
    height,
    coordinates: [
      [west, top],
      [right, top],
      [right, bottom],
      [west, bottom],
    ],
    pixels,
    alpha,
    weights: interpolationWeights(targets, points),
    series: { wind: byHour(data, 'wind'), rain: byHour(data, 'rain'), snow: byHour(data, 'snow') },
    buffer: new Float32Array(pixels.length),
  }
}

/** Writes one hour into an RGBA image held as 32 bit pixels (little endian). */
export function paintCorridor(
  corridor: Corridor,
  variable: WeatherVariable,
  hour: number,
  image: Uint32Array,
) {
  const { pixels, alpha, weights, buffer, series } = corridor
  interpolate(weights, series[variable][hour], buffer)
  const colors = [0, 1, 2, 3, 4].map((band) => {
    const rgb = parseInt(bandColor(band).slice(1), 16)
    return ((rgb & 0xff) << 16) | (rgb & 0xff00) | (rgb >> 16)
  })

  for (let i = 0; i < pixels.length; i += 1) {
    const value = buffer[i]
    image[pixels[i]] = Number.isNaN(value)
      ? 0
      : ((alpha[i] << 24) | colors[bandIndex(variable, value)]) >>> 0
  }
}

function byHour(data: Heatmap, variable: WeatherVariable): Float32Array[] {
  return data.hours.map(
    (hour) => new Float32Array(data[variable].map((series) => series[hour] ?? NaN)),
  )
}

function stampRoute(
  mask: Uint8Array,
  width: number,
  height: number,
  route: Point[],
  project: (lon: number, lat: number) => [number, number, number],
) {
  const [, , firstRadius] = project(...route[0])
  const length = route.slice(1).reduce((sum, point, index) => {
    const [x1, y1] = project(...route[index])
    const [x2, y2] = project(...point)
    return sum + Math.hypot(x2 - x1, y2 - y1)
  }, 0)
  // Discs a third of a radius apart overlap into a smooth band.
  const count = Math.max(Math.ceil(length / (firstRadius / 3)), 1)

  for (const [lon, lat] of resample(route, count)) {
    const [x, y, radius] = project(lon, lat)
    const fade = radius * (1 - SOLID_SHARE)
    const lastRow = Math.min(Math.ceil(y + radius), height - 1)
    const lastColumn = Math.min(Math.ceil(x + radius), width - 1)
    for (let row = Math.max(Math.floor(y - radius), 0); row <= lastRow; row += 1) {
      for (let column = Math.max(Math.floor(x - radius), 0); column <= lastColumn; column += 1) {
        const distance = Math.hypot(column + 0.5 - x, row + 0.5 - y)
        const strength = Math.min((radius - distance) / fade, 1)
        const index = row * width + column
        if (strength * OPACITY > mask[index]) mask[index] = strength * OPACITY
      }
    }
  }
}
