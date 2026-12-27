import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { App } from './App'
import type { Plan, Route } from './types'

vi.mock('./map/RouteMap', () => ({ RouteMap: () => null }))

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
    geometry: [],
    summary: {
      miles_by_level: { low: 700, moderate: 100, high: 0, severe: 0, no_travel: 0 },
      average_risk: 0.13,
      max_level: 'moderate',
    },
    checkpoints: [],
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

const planButton = () => screen.getByRole('button', { name: 'Plan trip' })

test('selects the recommended route and lets another be chosen', async () => {
  renderApp(vi.fn().mockResolvedValue(Response.json(PLAN)))
  fireEvent.click(planButton())

  const first = await screen.findByRole('button', { name: /Route 1.*Recommended/ })
  const second = screen.getByRole('button', { name: /Route 2/ })
  expect(first.getAttribute('aria-pressed')).toBe('true')

  fireEvent.click(second)

  expect(second.getAttribute('aria-pressed')).toBe('true')
  expect(first.getAttribute('aria-pressed')).toBe('false')
})

test('warns against departing when every route has No Travel miles', async () => {
  renderApp(vi.fn().mockResolvedValue(Response.json({ ...PLAN, travel_advised: false })))
  fireEvent.click(planButton())

  expect(await screen.findByText('Do not depart')).toBeTruthy()
  expect(screen.getByText('Least risky')).toBeTruthy()
  expect(screen.queryByText('Recommended')).toBeNull()
})

test("shows the server's error and retries", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({ error: { message: 'No route was found.' } }, { status: 422 }),
    )
    .mockResolvedValueOnce(Response.json(PLAN))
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
