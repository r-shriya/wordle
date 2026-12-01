// Pure logic for the row the player is currently typing. No React or DOM here,
// so every rule can be unit tested.

/**
 * Translate a key name (from a physical KeyboardEvent.key or an on-screen key)
 * into an input action, or null if the key should be ignored.
 */
export function interpretKey(key) {
  if (key === 'Enter') return { type: 'enter' }
  if (key === 'Backspace') return { type: 'backspace' }
  if (/^[a-zA-Z]$/.test(key)) return { type: 'letter', letter: key.toUpperCase() }
  return null
}

export const initialInputState = {
  current: '', // letters typed in the active row
  submitting: false, // true while a guess request is in flight
  rejections: 0, // rejected attempts on this row; each change replays the shake animation
}

export function inputReducer(state, action) {
  switch (action.type) {
    case 'add':
      if (state.submitting || state.current.length >= action.wordLength) return state
      return { ...state, current: state.current + action.letter }

    case 'remove':
      if (state.submitting || state.current === '') return state
      return { ...state, current: state.current.slice(0, -1) }

    case 'submitStart':
      return { ...state, submitting: true }

    case 'submitSuccess':
      // Reset rejections too, so the next row isn't created mid-shake
      return { ...state, current: '', submitting: false, rejections: 0 }

    case 'submitFailure':
      // Keep the letters so the player can fix a typo instead of retyping
      return { ...state, submitting: false, rejections: state.rejections + 1 }

    case 'reject':
      return { ...state, rejections: state.rejections + 1 }

    default:
      throw new Error(`Unknown input action: ${action.type}`)
  }
}
