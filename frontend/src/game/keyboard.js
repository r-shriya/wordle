// On-screen keyboard layout and key coloring.

export const KEYBOARD_ROWS = [
  ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
  ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L'],
  ['Enter', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', 'Backspace'],
]

// Higher rank wins: once a letter is known to be green it stays green.
const RANK = { absent: 1, present: 2, correct: 3 }

/** Map each guessed letter to the best status it has received in any guess. */
export function keyboardStatuses(guesses) {
  const statuses = {}
  for (const { feedback } of guesses) {
    for (const { letter, status } of feedback) {
      if (!statuses[letter] || RANK[status] > RANK[statuses[letter]]) {
        statuses[letter] = status
      }
    }
  }
  return statuses
}
