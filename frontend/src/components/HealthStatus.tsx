import { useQuery } from '@tanstack/react-query'

import { fetchHealth } from '../api/health'

export function HealthStatus() {
  const { data, isError } = useQuery({
    queryKey: ['health'],
    queryFn: ({ signal }) => fetchHealth(signal),
  })

  if (isError) {
    return <p role="alert">The server cannot be reached.</p>
  }
  return <p>Server status: {data ? data.status : 'checking'}</p>
}
