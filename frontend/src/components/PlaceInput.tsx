import { useQuery } from '@tanstack/react-query'
import { useId, useState, type KeyboardEvent } from 'react'

import { searchPlaces } from '../api/trips'
import { useDebouncedValue } from '../hooks/useDebouncedValue'
import type { Place } from '../types'

const MIN_QUERY_LENGTH = 2

interface Props {
  label: string
  value: Place | null
  onChange: (place: Place | null) => void
}

export function PlaceInput({ label, value, onChange }: Props) {
  const id = useId()
  const [text, setText] = useState(value?.label ?? '')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)

  const query = text.trim()
  const debounced = useDebouncedValue(query, 300)
  const searching = open && query.length >= MIN_QUERY_LENGTH && text !== value?.label
  const settled = searching && debounced === query
  const { data, isError } = useQuery({
    queryKey: ['places', debounced],
    queryFn: ({ signal }) => searchPlaces(debounced, signal),
    enabled: settled,
    staleTime: Infinity,
    retry: false,
  })
  const places = settled ? (data ?? []) : []

  function choose(place: Place) {
    setText(place.label)
    setOpen(false)
    onChange(place)
  }

  function handleKeyDown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      setOpen(false)
      return
    }
    if (!places.length) return

    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      const step = event.key === 'ArrowDown' ? 1 : -1
      setActive((active + step + places.length) % places.length)
    } else if (event.key === 'Enter') {
      event.preventDefault()
      choose(places[active])
    }
  }

  let status = ''
  if (searching && !places.length) {
    if (settled && isError) status = 'Place search failed. Type again to retry.'
    else if (settled && data) status = 'No places found.'
    else status = 'Searching...'
  }

  return (
    <div className="field place">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        role="combobox"
        aria-autocomplete="list"
        aria-expanded={places.length > 0}
        aria-controls={`${id}-list`}
        aria-activedescendant={places.length ? `${id}-${active}` : undefined}
        autoComplete="off"
        placeholder="City or address"
        value={text}
        onChange={(event) => {
          setText(event.target.value)
          setOpen(true)
          setActive(0)
          if (value) onChange(null)
        }}
        onFocus={(event) => event.target.select()}
        onBlur={() => setOpen(false)}
        onKeyDown={handleKeyDown}
      />
      <ul id={`${id}-list`} role="listbox" aria-label={label} hidden={!places.length}>
        {places.map((place, index) => (
          <li
            key={place.label}
            id={`${id}-${index}`}
            role="option"
            aria-selected={index === active}
            // Keeps focus in the input, so blur does not close the list before the click.
            onMouseDown={(event) => event.preventDefault()}
            onClick={() => choose(place)}
          >
            {place.label}
          </li>
        ))}
      </ul>
      <p className="hint" role="status">
        {status}
      </p>
    </div>
  )
}
