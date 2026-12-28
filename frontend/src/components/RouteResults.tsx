import { formatDuration, formatMiles } from '../lib/format'
import { LEVELS, levelOf } from '../lib/risk'
import type { Plan, Route } from '../types'

interface Props {
  plan: Plan
  selectedId: string
  onSelect: (id: string) => void
}

export function RouteResults({ plan, selectedId, onSelect }: Props) {
  const topLabel = plan.travel_advised ? 'Recommended' : 'Least risky'

  return (
    <>
      {!plan.travel_advised && (
        <p className="message warning" role="alert">
          Do not depart
        </p>
      )}
      <p className="reason">{plan.reason}</p>
      {plan.notices.map((notice) => (
        <p key={notice} className="message notice">
          {notice}
        </p>
      ))}
      <ol className="routes">
        {plan.routes.map((route) => (
          <li key={route.id} id={`route-${route.id}`}>
            <RouteCard
              route={route}
              label={route.id === plan.recommended_route_id ? topLabel : null}
              selected={route.id === selectedId}
              onSelect={() => onSelect(route.id)}
            />
          </li>
        ))}
      </ol>
      <p className="hint">Select a route, then click a checkpoint on the map for its weather.</p>
    </>
  )
}

interface CardProps {
  route: Route
  label: string | null
  selected: boolean
  onSelect: () => void
}

function RouteCard({ route, label, selected, onSelect }: CardProps) {
  const { miles_by_level, max_level } = route.summary
  const present = LEVELS.filter((level) => miles_by_level[level.key] > 0)

  return (
    <button type="button" className="card" aria-pressed={selected} onClick={onSelect}>
      <span className="card-title">
        <strong>Route {route.rank}</strong>
        {label && <span className="badge">{label}</span>}
      </span>
      <span className="card-trip">
        <span className="duration">{formatDuration(route.duration_s)}</span>
        <span>{formatMiles(route.distance_miles)}</span>
      </span>
      <span className="bar" aria-hidden="true">
        {present.map((level) => (
          <span
            key={level.key}
            style={{ flexGrow: miles_by_level[level.key], background: level.color }}
          />
        ))}
      </span>
      <span className="bar-labels">
        {present.map((level) => (
          <span key={level.key}>
            <i style={{ background: level.color }} />
            {level.label} {formatMiles(miles_by_level[level.key])}
          </span>
        ))}
      </span>
      <span className="worst">Worst level: {levelOf(max_level).label}</span>
    </button>
  )
}
