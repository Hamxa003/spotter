import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { App } from './App'
import type { Checkpoint, Plan, Route } from './types'

vi.mock('./map/RouteMap', () => ({ RouteMap: () => null }))
vi.mock('./components/ServerStatus', () => ({ ServerStatus: () => null }))

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function route(id: string, rank: number): Route {
  return {
    id,
    rank,
    distance_miles: 800,
    duration_s: 48000,
    geometry: [
      [-97, 32],
      [-84, 33],
    ],
    summary: {
      miles_by_level: { low: 700, moderate: 100, high: 0, severe: 0, no_travel: 0 },
      average_risk: 0.13,
      max_level: 'moderate',
    },
    checkpoints: [
      { mile: 0, eta_utc: '2027-01-05T14:00:00Z', timezone: 'America/Chicago' } as Checkpoint,
      { mile: 800, eta_utc: '2027-01-06T03:20:00Z', timezone: 'America/New_York' } as Checkpoint,
    ],
  }
}

const PLAN: Plan = {
  provider: 'valhalla',
  departure_utc: '2027-01-05T14:00:00Z',
  recommended_route_id: 'r2',
  travel_advised: true,
  reason: 'No Severe miles. It is also the fastest route.',
  notices: [],
  routes: [route('r2', 1), route('r1', 2)],
}

function renderApp(fetch: typeof globalThis.fetch) {
  vi.stubGlobal('fetch', fetch)
  render(
    <QueryClientProvider client={new QueryClient()}>
      <App />
    </QueryClientProvider>,
  )
}

function server(plan: Plan) {
  return vi.fn(async (url: RequestInfo | URL) =>
    url === '/api/heatmap'
      ? Response.json({ error: { message: 'Weather is unavailable.' } }, { status: 500 })
      : Response.json(plan),
  )
}

const planButton = () => screen.getByRole('button', { name: 'Plan trip' })

test('selects the recommended route and lets another be chosen', async () => {
  renderApp(server(PLAN))
  fireEvent.click(planButton())

  const first = await screen.findByRole('button', { name: /Route 1.*Recommended/ })
  const second = screen.getByRole('button', { name: /Route 2/ })
  expect(first.getAttribute('aria-pressed')).toBe('true')

  fireEvent.click(second)

  expect(second.getAttribute('aria-pressed')).toBe('true')
  expect(first.getAttribute('aria-pressed')).toBe('false')
})

test('warns against departing when every route has No Travel miles', async () => {
  renderApp(server({ ...PLAN, travel_advised: false }))
  fireEvent.click(planButton())

  expect(await screen.findByText('Do not depart')).toBeTruthy()
  expect(screen.getByText('Least risky')).toBeTruthy()
  expect(screen.queryByText('Recommended')).toBeNull()
})

test("shows the server's error and retries", async () => {
  const fetch = server(PLAN).mockResolvedValueOnce(
    Response.json({ error: { message: 'No route was found.' } }, { status: 422 }),
  )
  renderApp(fetch)
  fireEvent.click(planButton())

  expect(await screen.findByText('No route was found.')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Retry' }))

  expect(await screen.findByText(PLAN.reason)).toBeTruthy()
})

test('cancels the earlier request when a new trip is planned', async () => {
  const signals: AbortSignal[] = []
  renderApp((_url, init) => {
    signals.push(init!.signal!)
    return new Promise<Response>(() => {})
  })
  fireEvent.click(planButton())
  await vi.waitFor(() => expect(signals).toHaveLength(1))

  fireEvent.click(screen.getByRole('radio', { name: '50 mi' }))
  fireEvent.click(planButton())

  await vi.waitFor(() => expect(signals).toHaveLength(2))
  expect(signals[0].aborted).toBe(true)
  expect(signals[1].aborted).toBe(false)
})

test('keeps the routes when the weather map fails', async () => {
  renderApp(server(PLAN))
  fireEvent.click(planButton())

  expect(await screen.findByText(/Weather is unavailable/)).toBeTruthy()
  expect(screen.getByRole('button', { name: /Route 1/ })).toBeTruthy()
})

test('moving the slider changes the time without any request', async () => {
  const fetch = server(PLAN)
  renderApp(fetch)
  fireEvent.click(planButton())
  await screen.findByText(/Weather is unavailable/)
  const requests = fetch.mock.calls.length

  fireEvent.change(screen.getByRole('slider'), { target: { value: '5' } })

  expect(screen.getByText('Tue, Jan 5, 1:00 PM CST')).toBeTruthy()
  expect(fetch.mock.calls).toHaveLength(requests)
})

test('waits and asks again when the weather service is busy', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  const fetch = vi.fn(async (url: RequestInfo | URL) =>
    url === '/api/heatmap'
      ? Response.json({ error: { message: 'Busy.' } }, { status: 503 })
      : Response.json(PLAN),
  )
  const heatmapCalls = () => fetch.mock.calls.filter(([url]) => url === '/api/heatmap').length
  renderApp(fetch)
  fireEvent.click(planButton())

  expect(await screen.findByText(/weather service is busy/)).toBeTruthy()
  await vi.advanceTimersByTimeAsync(70_000)

  expect(await screen.findByText(/Busy\./)).toBeTruthy()
  expect(heatmapCalls()).toBe(3)
  vi.useRealTimers()
})
