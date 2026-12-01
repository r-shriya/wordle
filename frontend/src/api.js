// All communication with the backend goes through this file.

// Set VITE_API_URL (e.g. in frontend/.env.local) to point at another backend.
export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

/** An error from the API, carrying a message that is safe to show to the user. */
export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status // HTTP status code, or 0 if the server was unreachable
  }
}

async function request(path, { method = 'GET', body } = {}) {
  const options = { method }
  if (body !== undefined) {
    options.headers = { 'Content-Type': 'application/json' }
    options.body = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch(`${API_URL}${path}`, options)
  } catch {
    // fetch only rejects on network failure (server down, CORS, offline)
    throw new ApiError('Could not reach the server. Is the backend running?', 0)
  }

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    // The backend always sends errors as {"detail": "<readable message>"}
    throw new ApiError(data?.detail ?? `Request failed (${response.status})`, response.status)
  }
  return data
}

export function createGame(wordLength) {
  return request('/games', { method: 'POST', body: { word_length: wordLength } })
}

export function listGames() {
  return request('/games')
}

export function getGame(id) {
  return request(`/games/${encodeURIComponent(id)}`)
}

export function submitGuess(id, guess) {
  return request(`/games/${encodeURIComponent(id)}/guesses`, {
    method: 'POST',
    body: { guess },
  })
}
