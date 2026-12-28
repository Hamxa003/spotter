import { useState, type FormEvent } from 'react'

import { tomorrowMorning } from '../lib/format'
import type { Place, TripRequest } from '../types'
import { PlaceInput } from './PlaceInput'

const EXAMPLE_ORIGIN: Place = { label: 'Dallas, Texas, United States', lat: 32.7767, lon: -96.797 }
const EXAMPLE_DESTINATION: Place = {
  label: 'Atlanta, Georgia, United States',
  lat: 33.749,
  lon: -84.388,
}
const INTERVALS = [10, 25, 50]
const MAX_LOAD_LB = 80_000

export function TripForm({ onSubmit }: { onSubmit: (trip: TripRequest) => void }) {
  const [origin, setOrigin] = useState<Place | null>(EXAMPLE_ORIGIN)
  const [destination, setDestination] = useState<Place | null>(EXAMPLE_DESTINATION)
  const [departure, setDeparture] = useState(() => tomorrowMorning(new Date()))
  const [load, setLoad] = useState('42000')
  const [interval, setInterval] = useState(25)
  const [problem, setProblem] = useState('')

  function submit(event: FormEvent) {
    event.preventDefault()
    const loadLb = Number(load)

    if (!origin || !destination) {
      setProblem('Choose the origin and destination from the suggestions.')
    } else if (!departure) {
      setProblem('Enter a departure date and time.')
    } else if (!(loadLb > 0 && loadLb <= MAX_LOAD_LB)) {
      setProblem('Enter a load weight between 1 and 80,000 lb.')
    } else {
      setProblem('')
      onSubmit({ origin, destination, departure, load_lb: loadLb, interval_miles: interval })
    }
  }

  return (
    <form onSubmit={submit} noValidate>
      <div className="places">
        <PlaceInput label="Origin" value={origin} onChange={setOrigin} />
        <PlaceInput label="Destination" value={destination} onChange={setDestination} />
      </div>

      <div className="columns">
        <label className="field">
          Departure (origin time)
          <input
            type="datetime-local"
            value={departure}
            onChange={(event) => setDeparture(event.target.value)}
          />
        </label>

        <label className="field">
          Load (lb)
          <input
            type="number"
            inputMode="numeric"
            min="1"
            max={MAX_LOAD_LB}
            value={load}
            onChange={(event) => setLoad(event.target.value)}
          />
        </label>
      </div>

      <fieldset className="field">
        <legend>Check weather every</legend>
        <div className="intervals">
          {INTERVALS.map((miles) => (
            <label key={miles}>
              <input
                type="radio"
                name="interval"
                checked={interval === miles}
                onChange={() => setInterval(miles)}
              />
              <span>{miles} mi</span>
            </label>
          ))}
        </div>
      </fieldset>

      {problem && (
        <p className="message error" role="alert">
          {problem}
        </p>
      )}
      <button type="submit" className="primary">
        Plan trip
      </button>
    </form>
  )
}
