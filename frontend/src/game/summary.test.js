import { describe, expect, it } from 'vitest'
import { describeGame, groupGames, resultMessage } from './summary'

// Minimal game summaries in the shape GET /games returns.
const summary = (overrides) => ({
  id: 'x',
  word_length: 5,
  status: 'in_progress',
  guesses_used: 0,
  max_guesses: 6,
  answer: null,
  ...overrides,
})

describe('groupGames', () => {
  it('splits games into in progress and finished, keeping order', () => {
    const games = [
      summary({ id: 'a', status: 'won' }),
      summary({ id: 'b' }),
      summary({ id: 'c', status: 'lost' }),
      summary({ id: 'd' }),
    ]
    const { inProgress, finished } = groupGames(games)
    expect(inProgress.map((g) => g.id)).toEqual(['b', 'd'])
    expect(finished.map((g) => g.id)).toEqual(['a', 'c'])
  })

  it('handles an empty list', () => {
    expect(groupGames([])).toEqual({ inProgress: [], finished: [] })
  })
})

describe('describeGame (list rows)', () => {
  it('in progress shows guesses used', () => {
    expect(describeGame(summary({ word_length: 6, guesses_used: 2, max_guesses: 7 }))).toBe(
      '6 letters · 2/7 guesses',
    )
  })

  it('won shows the number of guesses and the answer', () => {
    expect(
      describeGame(summary({ status: 'won', guesses_used: 4, answer: 'CRANE' })),
    ).toBe('5 letters · Won in 4/6 · CRANE')
  })

  it('lost shows the answer', () => {
    expect(describeGame(summary({ status: 'lost', guesses_used: 6, answer: 'CRANE' }))).toBe(
      '5 letters · Lost · CRANE',
    )
  })
})

describe('resultMessage (end banner)', () => {
  // GameState shape (GET /games/{id}) has a guesses array instead of guesses_used
  const state = (overrides) => ({ max_guesses: 6, guesses: [], answer: 'CRANE', ...overrides })

  it('won on the first guess', () => {
    expect(resultMessage(state({ status: 'won', guesses: [{}] }))).toBe('Genius! You got it in 1/6.')
  })

  it('won on a later guess', () => {
    expect(resultMessage(state({ status: 'won', guesses: [{}, {}, {}, {}] }))).toBe(
      'You got it in 4/6!',
    )
  })

  it('won on the very last guess', () => {
    expect(resultMessage(state({ status: 'won', guesses: Array(6).fill({}) }))).toBe(
      'Phew! You got it in 6/6.',
    )
  })

  it('lost reveals the answer', () => {
    expect(resultMessage(state({ status: 'lost', guesses: Array(6).fill({}) }))).toBe(
      'The word was CRANE.',
    )
  })

  it('in progress has no message', () => {
    expect(resultMessage(state({ status: 'in_progress', answer: null }))).toBeNull()
  })
})
