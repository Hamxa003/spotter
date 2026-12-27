import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { PlaceInput } from './PlaceInput'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('searches once after typing stops and picks a place with the keyboard', async () => {
  const places = [
    { label: 'Chicago, Illinois', lat: 41.88, lon: -87.63 },
    { label: 'Chico, California', lat: 39.73, lon: -121.84 },
  ]
  const fetch = vi.fn().mockResolvedValue(Response.json(places))
  vi.stubGlobal('fetch', fetch)
  const onChange = vi.fn()
  render(
    <QueryClientProvider client={new QueryClient()}>
      <PlaceInput label="Origin" value={null} onChange={onChange} />
    </QueryClientProvider>,
  )
  const input = screen.getByRole('combobox')

  for (const value of ['ch', 'chi', 'chic']) {
    fireEvent.change(input, { target: { value } })
  }
  await screen.findAllByRole('option')
  fireEvent.keyDown(input, { key: 'ArrowDown' })
  fireEvent.keyDown(input, { key: 'Enter' })

  expect(fetch).toHaveBeenCalledTimes(1)
  expect(fetch.mock.calls[0][0]).toBe('/api/geocode?q=chic')
  expect(onChange).toHaveBeenLastCalledWith(places[1])
  expect(screen.queryByRole('option')).toBeNull()
})
