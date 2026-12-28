import { useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

import { checkHealth } from '../api/trips'

// Free hosting stops the server when idle. A running one answers well within this.
const SLOW_MS = 3000
const ATTEMPTS = 12
const RETRY_MS = 5000

/** Wakes the server as soon as the page opens, and says so if that takes a while. */
export function ServerStatus() {
  const [slow, setSlow] = useState(false)
  const { isPending } = useQuery({
    queryKey: ['health'],
    queryFn: ({ signal }) => checkHealth(signal),
    retry: ATTEMPTS - 1,
    retryDelay: RETRY_MS,
    refetchOnWindowFocus: false,
  })

  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), SLOW_MS)
    return () => clearTimeout(timer)
  }, [])

  if (!slow || !isPending) return null
  return (
    <p className="message notice" role="status">
      Waking the server. The first load can take up to a minute.
    </p>
  )
}
