import { useQuery } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'

import { planTrip } from './api/trips'
import { Legend } from './components/Legend'
import { RouteResults } from './components/RouteResults'
import { TripForm } from './components/TripForm'
import { RouteMap } from './map/RouteMap'
import type { Route, TripRequest } from './types'

const NO_ROUTES: Route[] = []
const PHONE_QUERY = '(max-width: 760px)'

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

  function selectFromMap(id: string) {
    setChosenId(id)
    if (!isPhone()) document.getElementById(`route-${id}`)?.scrollIntoView({ block: 'nearest' })
  }

  function submit(next: TripRequest) {
    setChosenId(null)
    if (JSON.stringify(next) === JSON.stringify(trip)) refetch()
    else setTrip(next)
  }

  return (
    <div className="app">
      <div className="panel">
        <header>
          <h1>Weather-Aware Truck Routing</h1>
          <p>Compare routes by the weather your truck will meet on the way.</p>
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
        </header>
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
        <RouteMap routes={routes} selectedId={selectedId} onSelect={selectFromMap} />
        <Legend />
      </main>
    </div>
  )
}
