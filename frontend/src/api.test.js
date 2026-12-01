import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { API_URL, ApiError, createGame, getGame, listGames, submitGuess } from './api'

// Replace the browser's fetch with a fake we control.
function mockFetchOnce({ status = 200, body = {} } = {}) {
  fetch.mockResolvedValueOnce({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  })
}

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn())
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('API requests', () => {
  it('defaults to the local backend', () => {
    expect(API_URL).toBe('http://localhost:8000')
  })

  it('createGame POSTs the word length', async () => {
    mockFetchOnce({ status: 201, body: { id: 'abc' } })
    const game = await createGame(7)

    expect(game).toEqual({ id: 'abc' })
    const [url, options] = fetch.mock.calls[0]
    expect(url).toBe(`${API_URL}/games`)
    expect(options.method).toBe('POST')
    expect(JSON.parse(options.body)).toEqual({ word_length: 7 })
    expect(options.headers['Content-Type']).toBe('application/json')
  })

  it('listGames GETs /games', async () => {
    mockFetchOnce({ body: [] })
    expect(await listGames()).toEqual([])
    expect(fetch.mock.calls[0][0]).toBe(`${API_URL}/games`)
  })

  it('getGame GETs one game', async () => {
    mockFetchOnce({ body: { id: 'abc' } })
    await getGame('abc')
    expect(fetch.mock.calls[0][0]).toBe(`${API_URL}/games/abc`)
  })

  it('submitGuess POSTs the guess', async () => {
    mockFetchOnce({ body: { id: 'abc' } })
    await submitGuess('abc', 'CRANE')
    const [url, options] = fetch.mock.calls[0]
    expect(url).toBe(`${API_URL}/games/abc/guesses`)
    expect(JSON.parse(options.body)).toEqual({ guess: 'CRANE' })
  })
})

describe('API errors', () => {
  it('throws ApiError with the server message and status', async () => {
    mockFetchOnce({ status: 422, body: { detail: 'Not in word list' } })
    const error = await submitGuess('abc', 'ABCDE').catch((e) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error.message).toBe('Not in word list')
    expect(error.status).toBe(422)
  })

  it('falls back to a generic message when the body has no detail', async () => {
    fetch.mockResolvedValueOnce({
      ok: false,
      status: 500,
      json: async () => {
        throw new SyntaxError('not JSON')
      },
    })
    const error = await getGame('abc').catch((e) => e)
    expect(error.message).toBe('Request failed (500)')
    expect(error.status).toBe(500)
  })

  it('explains when the server cannot be reached', async () => {
    fetch.mockRejectedValueOnce(new TypeError('Failed to fetch'))
    const error = await listGames().catch((e) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error.message).toMatch(/could not reach the server/i)
    expect(error.status).toBe(0)
  })
})
