import { LAST_HOUR } from '../lib/timeline'
import { LEVELS, NO_FORECAST_COLOR } from '../lib/risk'
import { bandColor, SCALES } from '../lib/weatherScale'
import type { MapLayer, WeatherVariable } from '../types'

const LAYERS: MapLayer[] = ['trip', 'wind', 'rain', 'snow']

interface Props {
  layer: MapLayer
  onLayer: (layer: MapLayer) => void
  area: boolean
  onArea: (area: boolean) => void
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
  return (
    <section className="timeline" aria-label="Weather along the routes">
      <div className="timeline-row">
        <div className="segmented" role="radiogroup" aria-label="Route colours">
          {LAYERS.map((layer) => (
            <label key={layer}>
              <input
                type="radio"
                name="layer"
                checked={props.layer === layer}
                onChange={() => props.onLayer(layer)}
              />
              <span>{layer === 'trip' ? 'Trip risk' : SCALES[layer].label}</span>
            </label>
          ))}
        </div>
        {props.layer !== 'trip' && (
          <label className="toggle">
            <input
              type="checkbox"
              checked={props.area}
              onChange={(event) => props.onArea(event.target.checked)}
            />
            Area shading
          </label>
        )}
      </div>
      {props.layer === 'trip' ? <RiskScale /> : <WeatherScale variable={props.layer} />}
      <div className="timeline-row slider">
        <button
          type="button"
          className="play"
          aria-label={props.playing ? 'Pause' : 'Play'}
          onClick={props.onTogglePlay}
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d={props.playing ? 'M7 5h4v14H7zM13 5h4v14h-4z' : 'M8 5l11 7-11 7z'} />
          </svg>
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
        <p className="hint" role="status">
          {props.waiting
            ? 'The weather service is busy. The forecast layers will load in about a minute.'
            : 'Loading the forecast layers...'}
        </p>
      )}
      {props.error && (
        <div className="message error" role="alert">
          The forecast layers could not be loaded. {props.error}{' '}
          <button type="button" onClick={props.onRetry}>
            Retry
          </button>
        </div>
      )}
    </section>
  )
}

function RiskScale() {
  return (
    <ul className="scale" aria-label="Risk when the truck arrives">
      {LEVELS.map((level) => (
        <li key={level.key}>
          <i style={{ background: level.color }} />
          {level.label}
        </li>
      ))}
      <li className="scale-note">when your truck gets there</li>
    </ul>
  )
}

function WeatherScale({ variable }: { variable: WeatherVariable }) {
  const { label, unit, bands } = SCALES[variable]

  return (
    <ul className="scale" aria-label={`${label} scale in ${unit}`}>
      {bands.map((band, index) => (
        <li key={band}>
          <i style={{ background: bandColor(index) }} />
          {band}
        </li>
      ))}
      <li>
        <i style={{ background: NO_FORECAST_COLOR }} />
        No forecast
      </li>
      <li className="scale-note">{unit} at the time below</li>
    </ul>
  )
}
