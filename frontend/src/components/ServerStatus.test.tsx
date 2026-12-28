import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'

import { ServerStatus } from './ServerStatus'

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

async function renderAndWait(fetch: typeof globalThis.fetch) {
  vi.stubGlobal('fetch', fetch)
  render(
    <QueryClientProvider client={new QueryClient()}>
      <ServerStatus />
    </QueryClientProvider>,
  )
  await act(() => vi.advanceTimersByTimeAsync(4000))
}

test('says the server is waking when it is slow to answer', async () => {
  await renderAndWait(() => new Promise<Response>(() => {}))

  expect(screen.getByText(/Waking the server/)).toBeTruthy()
})

test('stays quiet when the server answers', async () => {
  await renderAndWait(async () => Response.json({ status: 'ok' }))

  expect(screen.queryByText(/Waking the server/)).toBeNull()
})
