import { useEffect, useState } from 'react'

import { LAST_HOUR } from '../lib/timeline'

const STEP_MS = 350

export function useHourPlayer() {
  const [hour, setHour] = useState(0)
  const [playing, setPlaying] = useState(false)
  const running = playing && hour < LAST_HOUR

  useEffect(() => {
    if (!running) return
    const timer = setTimeout(() => setHour((current) => current + 1), STEP_MS)
    return () => clearTimeout(timer)
  }, [running, hour])

  return {
    hour,
    playing: running,
    seek(next: number) {
      setPlaying(false)
      setHour(next)
    },
    toggle() {
      if (!running && hour === LAST_HOUR) setHour(0)
      setPlaying(!running)
    },
  }
}
