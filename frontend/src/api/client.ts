const UNREACHABLE = 'The server cannot be reached. Check your connection and try again.'

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

export async function requestJson<T>(url: string, init: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, init)
  } catch (error) {
    if (init.signal?.aborted) throw error
    throw new Error(UNREACHABLE, { cause: error })
  }

  const body = await response.json().catch(() => null)
  if (!response.ok || body === null) {
    throw new ApiError(body?.error?.message ?? UNREACHABLE, response.status)
  }
  return body
}
