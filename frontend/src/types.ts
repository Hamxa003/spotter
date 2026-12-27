export type LevelKey = 'low' | 'moderate' | 'high' | 'severe' | 'no_travel'

export interface Place {
  label: string
  lat: number
  lon: number
}

export interface TripRequest {
  origin: Place
  destination: Place
  departure: string
  load_lb: number
  interval_miles: number
}

export interface Checkpoint {
  mile: number
  lat: number
  lon: number
  eta_utc: string
  timezone: string
  wind_mph: number
  gust_mph: number
  rain_in_hr: number
  snow_in_hr: number
  level: LevelKey
  cause: 'wind' | 'rain' | 'snow' | null
  load_adjusted: boolean
}

export interface Route {
  id: string
  rank: number
  distance_miles: number
  duration_s: number
  geometry: [number, number][]
  summary: {
    miles_by_level: Record<LevelKey, number>
    average_risk: number
    max_level: LevelKey
  }
  checkpoints: Checkpoint[]
}

export interface Plan {
  provider: string
  departure_utc: string
  recommended_route_id: string
  travel_advised: boolean
  reason: string
  notices: string[]
  routes: Route[]
}
