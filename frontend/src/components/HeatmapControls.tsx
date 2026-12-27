import { bandColor, SCALES } from '../lib/weatherScale'
import { LAST_HOUR } from '../lib/timeline'
import type { WeatherVariable } from '../types'

interface Props {
  variable: WeatherVariable
  onVariable: (variable: WeatherVariable) => void
  hour: number
  onHour: (hour: number) => void
  playing: boolean
  onTogglePlay: () => void
  timeLabel: string
  truckLabel: string
  loading: boolean
  waiting: boolean
  error: string | null
  onRetry: () => void
}

export function HeatmapControls(props: Props) {
  const scale = SCALES[props.variable]

  return (
    <section className="timeline" aria-label="Weather along the routes">
      <div className="timeline-row">
        <div className="segmented" role="radiogroup" aria-label="Weather shown on the map">
          {(Object.keys(SCALES) as WeatherVariable[]).map((key) => (
            <label key={key}>
              <input
                type="radio"
                name="weather"
                checked={props.variable === key}
                onChange={() => props.onVariable(key)}
              />
              <span>{SCALES[key].label}</span>
            </label>
          ))}
        </div>
        <ul className="scale" aria-label={`${scale.label} scale in ${scale.unit}`}>
          {scale.bands.map((band, index) => (
            <li key={band}>
              <i style={{ background: bandColor(index) }} />
              {band}
            </li>
          ))}
          <li>{scale.unit}</li>
        </ul>
      </div>
      <div className="timeline-row">
        <button type="button" className="play" onClick={props.onTogglePlay}>
          {props.playing ? 'Pause' : 'Play'}
        </button>
        <input
          type="range"
          min="0"
          max={LAST_HOUR}
          value={props.hour}
          aria-label="Hours after departure"
          aria-valuetext={props.timeLabel}
          onChange={(event) => props.onHour(Number(event.target.value))}
        />
      </div>
      <p className="timeline-status">
        <strong>{props.timeLabel}</strong>
        <span>
          {props.hour} h after departure. {props.truckLabel}.
        </span>
      </p>
      {props.loading && (
        <p role="status">
          {props.waiting
            ? 'The weather service is busy. The weather map will load in about a minute.'
            : 'Loading the weather map...'}
        </p>
      )}
      {props.error && (
        <p className="message error" role="alert">
          The weather map could not be loaded. {props.error}{' '}
          <button type="button" onClick={props.onRetry}>
            Retry
          </button>
        </p>
      )}
    </section>
  )
}
