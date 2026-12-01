// Text and grouping for the game list and the end-of-game banner.

/** Split games (already newest first) into unfinished and finished. */
export function groupGames(games) {
  return {
    inProgress: games.filter((g) => g.status === 'in_progress'),
    finished: games.filter((g) => g.status !== 'in_progress'),
  }
}

/** One-line description of a game summary for the home page list. */
export function describeGame(game) {
  const length = `${game.word_length} letters`
  if (game.status === 'won') {
    return `${length} · Won in ${game.guesses_used}/${game.max_guesses} · ${game.answer}`
  }
  if (game.status === 'lost') {
    return `${length} · Lost · ${game.answer}`
  }
  return `${length} · ${game.guesses_used}/${game.max_guesses} guesses`
}

/** Banner text for a finished game (full game state), or null if still in progress. */
export function resultMessage(game) {
  const used = game.guesses.length
  if (game.status === 'won') {
    if (used === 1) return `Genius! You got it in 1/${game.max_guesses}.`
    if (used === game.max_guesses) return `Phew! You got it in ${used}/${game.max_guesses}.`
    return `You got it in ${used}/${game.max_guesses}!`
  }
  if (game.status === 'lost') {
    return `The word was ${game.answer}.`
  }
  return null
}
