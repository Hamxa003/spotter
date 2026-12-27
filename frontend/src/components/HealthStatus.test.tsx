import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { HealthStatus } from './HealthStatus'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function renderWithResponse(response: Response) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <HealthStatus />
    </QueryClientProvider>,
  )
}

test('shows the status returned by the server', async () => {
  renderWithResponse(Response.json({ status: 'ok' }))

  expect(await screen.findByText('Server status: ok')).toBeTruthy()
})

test('reports a failed health check', async () => {
  renderWithResponse(new Response(null, { status: 502 }))

  expect(await screen.findByRole('alert')).toBeTruthy()
})
