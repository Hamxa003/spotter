const UNREACHABLE = 'The server cannot be reached. Check your connection and try again.'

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
    throw new Error(body?.error?.message ?? UNREACHABLE)
  }
  return body
}
