import { LEVELS } from '../lib/risk'

export function Legend() {
  return (
    <ul className="legend" aria-label="Risk levels">
      {LEVELS.map((level) => (
        <li key={level.key}>
          <i style={{ background: level.color }} />
          {level.label}
        </li>
      ))}
    </ul>
  )
}
