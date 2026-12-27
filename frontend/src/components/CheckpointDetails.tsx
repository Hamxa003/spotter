import { formatTime } from '../lib/format'
import { levelOf, loadRule } from '../lib/risk'
import type { Checkpoint } from '../types'

const CAUSES = { wind: 'Wind', rain: 'Rain', snow: 'Snow' }

export function CheckpointDetails({ checkpoint }: { checkpoint: Checkpoint }) {
  const level = levelOf(checkpoint.level)
  const rule = loadRule(checkpoint)

  return (
    <div className="details">
      <p className="details-level">
        <i style={{ background: level.color }} />
        <strong>{level.label}</strong> at mile {Math.round(checkpoint.mile)}
      </p>
      <dl>
        <dt>ETA</dt>
        <dd>{formatTime(checkpoint.eta_utc, checkpoint.timezone)}</dd>
        <dt>Wind</dt>
        <dd>{Math.round(checkpoint.wind_mph)} mph</dd>
        <dt>Gusts</dt>
        <dd>{Math.round(checkpoint.gust_mph)} mph</dd>
        <dt>Rain</dt>
        <dd>{checkpoint.rain_in_hr.toFixed(2)} in/hr</dd>
        <dt>Snow</dt>
        <dd>{checkpoint.snow_in_hr.toFixed(2)} in/hr</dd>
        <dt>Cause</dt>
        <dd>{checkpoint.cause ? CAUSES[checkpoint.cause] : 'None'}</dd>
      </dl>
      {rule && <p>{rule}</p>}
    </div>
  )
}
