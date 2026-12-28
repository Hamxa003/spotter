import type { Heatmap, HeatmapRequest, Place, Plan, TripRequest } from '../types'
import { requestJson } from './client'

export function checkHealth(signal?: AbortSignal): Promise<{ status: string }> {
  return requestJson('/api/health', { signal })
}

export function searchPlaces(query: string, signal?: AbortSignal): Promise<Place[]> {
  return requestJson(`/api/geocode?${new URLSearchParams({ q: query })}`, { signal })
}

export function planTrip(trip: TripRequest, signal?: AbortSignal): Promise<Plan> {
  return requestJson('/api/trips/plan', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(trip),
    signal,
  })
}

export function fetchHeatmap(request: HeatmapRequest, signal?: AbortSignal): Promise<Heatmap> {
  return requestJson('/api/heatmap', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
    signal,
  })
}
