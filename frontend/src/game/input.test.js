import { describe, expect, it } from 'vitest'
import { initialInputState, inputReducer, interpretKey } from './input'

describe('interpretKey', () => {
  it.each([
    ['a', { type: 'letter', letter: 'A' }],
    ['Z', { type: 'letter', letter: 'Z' }],
    ['Enter', { type: 'enter' }],
    ['Backspace', { type: 'backspace' }],
  ])('%s -> %o', (key, expected) => {
    expect(interpretKey(key)).toEqual(expected)
  })

  it.each(['Shift', 'Tab', '1', ' ', 'F5', 'ArrowLeft', 'é', 'ab'])('ignores %s', (key) => {
    expect(interpretKey(key)).toBeNull()
  })
})

describe('inputReducer', () => {
  const typed = (current) => ({ ...initialInputState, current })

  it('adds letters up to the word length', () => {
    let state = initialInputState
    for (const letter of 'CRANE') {
      state = inputReducer(state, { type: 'add', letter, wordLength: 5 })
    }
    expect(state.current).toBe('CRANE')
  })

  it('ignores letters once the row is full', () => {
    const state = inputReducer(typed('CRANE'), { type: 'add', letter: 'S', wordLength: 5 })
    expect(state.current).toBe('CRANE')
  })

  it('removes the last letter', () => {
    expect(inputReducer(typed('CRA'), { type: 'remove' }).current).toBe('CR')
  })

  it('removing from an empty row does nothing', () => {
    expect(inputReducer(initialInputState, { type: 'remove' }).current).toBe('')
  })

  it('ignores typing while a guess is being submitted', () => {
    const submitting = inputReducer(typed('CRANE'), { type: 'submitStart' })
    expect(submitting.submitting).toBe(true)
    expect(inputReducer(submitting, { type: 'remove' }).current).toBe('CRANE')
    expect(
      inputReducer({ ...submitting, current: 'CRAN' }, { type: 'add', letter: 'E', wordLength: 5 })
        .current,
    ).toBe('CRAN')
  })

  it('clears the row after a successful submit', () => {
    const state = inputReducer({ ...typed('CRANE'), submitting: true }, { type: 'submitSuccess' })
    expect(state).toEqual({ ...initialInputState, rejections: 0 })
  })

  it('resets the rejection count after a successful submit, so the next row does not shake', () => {
    const state = inputReducer(
      { current: 'CRANE', submitting: true, rejections: 2 },
      { type: 'submitSuccess' },
    )
    expect(state.rejections).toBe(0)
  })

  it('keeps the letters and counts a rejection after a failed submit', () => {
    const state = inputReducer({ ...typed('ABCDE'), submitting: true }, { type: 'submitFailure' })
    expect(state.current).toBe('ABCDE')
    expect(state.submitting).toBe(false)
    expect(state.rejections).toBe(1)
  })

  it('counts a rejection without submitting (e.g. too few letters)', () => {
    const state = inputReducer(typed('CRA'), { type: 'reject' })
    expect(state.current).toBe('CRA')
    expect(state.rejections).toBe(1)
  })

  it('returns the same object when nothing changes (avoids re-renders)', () => {
    const state = typed('CRANE')
    expect(inputReducer(state, { type: 'add', letter: 'S', wordLength: 5 })).toBe(state)
  })
})
