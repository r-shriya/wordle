import { describe, expect, it } from 'vitest'
import { KEYBOARD_ROWS, keyboardStatuses } from './keyboard'

// Build a guess in the API's shape from a word and a string of c/p/a codes.
function guess(word, codes) {
  const names = { c: 'correct', p: 'present', a: 'absent' }
  return {
    word,
    feedback: [...word].map((letter, i) => ({ letter, status: names[codes[i]] })),
  }
}

describe('keyboardStatuses', () => {
  it('is empty before any guesses', () => {
    expect(keyboardStatuses([])).toEqual({})
  })

  it('records each letter status from a guess', () => {
    expect(keyboardStatuses([guess('NACRE', 'pppac')])).toEqual({
      N: 'present',
      A: 'present',
      C: 'present',
      R: 'absent',
      E: 'correct',
    })
  })

  it('upgrades a letter from yellow to green in a later guess', () => {
    const statuses = keyboardStatuses([guess('ARISE', 'paaaa'), guess('CRANE', 'aacaa')])
    expect(statuses.A).toBe('correct')
  })

  it('never downgrades green back to yellow or gray', () => {
    const statuses = keyboardStatuses([guess('CRANE', 'aacaa'), guess('ABBEY', 'paaaa')])
    expect(statuses.A).toBe('correct')
  })

  it('a duplicate letter takes its best status within one guess', () => {
    // EERIE vs ABIDE: first two E's are gray, last E is green -> key is green
    expect(keyboardStatuses([guess('EERIE', 'aaapc')]).E).toBe('correct')
  })
})

describe('KEYBOARD_ROWS', () => {
  it('has every letter A-Z exactly once, plus Enter and Backspace', () => {
    const keys = KEYBOARD_ROWS.flat()
    const letters = keys.filter((k) => k.length === 1).sort()
    expect(letters.join('')).toBe('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
    expect(keys).toContain('Enter')
    expect(keys).toContain('Backspace')
  })
})
