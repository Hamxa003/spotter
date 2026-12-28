import { useQuery } from '@tanstack/react-query'
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'

import { ApiError } from './api/client'
import { fetchHeatmap, planTrip } from './api/trips'
import { HeatmapControls } from './components/HeatmapControls'
import { MapBoundary } from './components/MapBoundary'
import { RouteResults } from './components/RouteResults'
import { ServerStatus } from './components/ServerStatus'
import { TripForm } from './components/TripForm'
import { useHourPlayer } from './hooks/useHourPlayer'
import { resample } from './lib/geometry'
import { routeWeather } from './lib/routeWeather'
import { riskSegments, type Segment } from './lib/segments'
import { hourLabel, truckTracker } from './lib/timeline'
import type { MapLayer, Route, TripRequest } from './types'

// The map library is large, so the form does not wait for it.
const RouteMap = lazy(() =>
  import('./map/RouteMap').then((module) => ({ default: module.RouteMap })),
)

const NO_ROUTES: Route[] = []
const NO_SEGMENTS: Segment[] = []
const PHONE_QUERY = '(max-width: 760px)'
// The weather map only needs the rough shape of each road.
const MILES_BETWEEN_OUTLINE_POINTS = 10
// A long trip can use up the weather service's limit for the minute. The server
// keeps what it already fetched, so a later attempt only asks for the rest.
const HEATMAP_RETRIES = 2
const HEATMAP_RETRY_MS = 35_000

export function App() {
  const [trip, setTrip] = useState<TripRequest | null>(null)
  const [chosenId, setChosenId] = useState<string | null>(null)

  // TanStack Query aborts the previous request when the key changes.
  const {
    data: plan,
    error,
    isFetching,
    refetch,
  } = useQuery({
    queryKey: ['plan', trip],
    queryFn: ({ signal }) => planTrip(trip!, signal),
    enabled: trip !== null,
    staleTime: Infinity,
    retry: false,
  })

  const routes = plan?.routes ?? NO_ROUTES
  const selectedId = chosenId ?? plan?.recommended_route_id ?? ''

  const mapRef = useRef<HTMLElement>(null)
  const isPhone = () => window.matchMedia?.(PHONE_QUERY).matches ?? false

  // On a phone the results start below the form, out of sight.
  useEffect(() => {
    if (plan && isPhone()) mapRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [plan])

  const player = useHourPlayer()
  const [layer, setLayer] = useState<MapLayer>('trip')
  const [area, setArea] = useState(false)

  const heatmapRequest = useMemo(
    () =>
      plan && {
        departure_utc: plan.departure_utc,
        routes: plan.routes.map((route) =>
          resample(
            route.geometry,
            Math.ceil(route.distance_miles / MILES_BETWEEN_OUTLINE_POINTS),
          ),
        ),
      },
    [plan],
  )
  // Starts only once there are routes, so a failure here leaves them in place.
  const heatmap = useQuery({
    queryKey: ['heatmap', heatmapRequest],
    queryFn: ({ signal }) => fetchHeatmap(heatmapRequest!, signal),
    enabled: heatmapRequest !== undefined,
    staleTime: Infinity,
    retry: (failures, error) =>
      error instanceof ApiError && error.status === 503 && failures < HEATMAP_RETRIES,
    retryDelay: HEATMAP_RETRY_MS,
  })

  const selected = routes.find((route) => route.id === selectedId)
  const trackTruck = useMemo(() => selected && truckTracker(selected), [selected])
  const truck = useMemo(() => trackTruck?.(player.hour), [trackTruck, player.hour])

  const forecastLine = useMemo(
    () => selected && heatmap.data && routeWeather(selected, heatmap.data),
    [selected, heatmap.data],
  )
  const segments = useMemo(() => {
    if (!selected) return NO_SEGMENTS
    if (layer === 'trip') return riskSegments(selected)
    return (
      forecastLine?.(layer, player.hour) ?? [
        { level: 'unknown' as const, points: selected.geometry },
      ]
    )
  }, [selected, layer, forecastLine, player.hour])

  // Trip risk does not change with time, so using the timeline switches to a forecast.
  function showForecast() {
    if (layer === 'trip') setLayer('wind')
  }

  function selectFromMap(id: string) {
    setChosenId(id)
    if (!isPhone()) document.getElementById(`route-${id}`)?.scrollIntoView({ block: 'nearest' })
  }

  function submit(next: TripRequest) {
    setChosenId(null)
    player.seek(0)
    if (JSON.stringify(next) === JSON.stringify(trip)) refetch()
    else setTrip(next)
  }

  return (
    <div className="app">
      <div className="panel">
        <header className="brand">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M2 6h12v10H2zM15 9h4l3 4v3h-7zM6 20a2 2 0 1 0 0-4 2 2 0 0 0 0 4zm12 0a2 2 0 1 0 0-4 2 2 0 0 0 0 4z" />
          </svg>
          <div>
            <h1>Weather-Aware Truck Routing</h1>
            <p>Compare routes by the weather your truck will meet on the way.</p>
          </div>
        </header>
        <div className="planner">
          <ServerStatus />
          <TripForm onSubmit={submit} />
          {isFetching && (
            <p className="message loading" role="status">
              Finding routes and checking the weather. This can take up to a minute.
            </p>
          )}
          {error && !isFetching && (
            <div className="message error" role="alert">
              <p>{error.message}</p>
              <button type="button" onClick={() => refetch()}>
                Retry
              </button>
            </div>
          )}
        </div>
        <section className="results" aria-label="Routes">
          {plan ? (
            <RouteResults plan={plan} selectedId={selectedId} onSelect={setChosenId} />
          ) : (
            !trip && (
              <p className="hint">
                An example trip is filled in. Press Plan trip to see up to 3 routes and the risk
                along each.
              </p>
            )
          )}
        </section>
      </div>
      <main ref={mapRef}>
        <div className="map-area">
          <MapBoundary>
            <Suspense fallback={<p className="map map-loading">Loading the map...</p>}>
              <RouteMap
                routes={routes}
                selectedId={selectedId}
                segments={segments}
                onSelect={selectFromMap}
                weather={
                  area && layer !== 'trip' && heatmap.data
                    ? { data: heatmap.data, variable: layer, hour: player.hour }
                    : null
                }
                truck={truck?.point ?? null}
              />
            </Suspense>
          </MapBoundary>
        </div>
        {plan && truck && (
          <HeatmapControls
            layer={layer}
            onLayer={setLayer}
            area={area}
            onArea={setArea}
            hour={player.hour}
            onHour={(hour) => {
              showForecast()
              player.seek(hour)
            }}
            playing={player.playing}
            onTogglePlay={() => {
              showForecast()
              player.toggle()
            }}
            timeLabel={hourLabel(
              plan.departure_utc,
              player.hour,
              plan.routes[0].checkpoints[0].timezone,
            )}
            truckLabel={truck.label}
            loading={heatmap.isFetching}
            waiting={heatmap.isFetching && heatmap.failureCount > 0}
            error={heatmap.isFetching ? null : (heatmap.error?.message ?? null)}
            onRetry={() => heatmap.refetch()}
          />
        )}
      </main>
    </div>
  )
}
