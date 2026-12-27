import type { WeatherVariable } from '../types'
import { LEVELS } from './risk'

interface Scale {
  label: string
  unit: string
  /** Lower bounds of Moderate, High, Severe and No Travel, as the server rates them. */
  bounds: [number, number, number, number]
  bands: string[]
}

export const SCALES: Record<WeatherVariable, Scale> = {
  wind: {
    label: 'Wind',
    unit: 'mph',
    bounds: [25, 35, 45, 55],
    bands: ['<25', '25-34', '35-44', '45-54', '55+'],
  },
  rain: {
    label: 'Rain',
    unit: 'in/hr',
    bounds: [0.1, 0.25, 0.5, 1],
    bands: ['<0.10', '0.10-0.25', '0.25-0.50', '0.50-1.00', '>1.00'],
  },
  snow: {
    label: 'Snow',
    unit: 'in/hr',
    bounds: [0.5, 1, 2, 3],
    bands: ['<0.5', '0.5-1', '1-2', '2-3', '>3'],
  },
}

export function bandIndex(variable: WeatherVariable, value: number): number {
  const [moderate, high, severe, noTravel] = SCALES[variable].bounds
  // Rain and snow are only No Travel above the last bound, wind from it.
  if (value > noTravel || (variable === 'wind' && value === noTravel)) return 4
  if (value >= severe) return 3
  if (value >= high) return 2
  if (value >= moderate) return 1
  return 0
}

export function bandColor(band: number): string {
  return LEVELS[band].color
}
