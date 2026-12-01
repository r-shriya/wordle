import './Board.css'
import Tile from './Tile.jsx'

/**
 * The grid of guesses: scored rows for past guesses, the row being typed,
 * then empty rows, for `maxGuesses` rows of `wordLength` tiles in total.
 */
function Board({ wordLength, maxGuesses, guesses, current, showCurrentRow, shakeKey }) {
  const rows = guesses.map((guess, i) => (
    <div className="board-row" key={`guess-${i}`} role="group" aria-label={`Guess ${i + 1}: ${guess.word}`}>
      {guess.feedback.map(({ letter, status }, j) => (
        <Tile key={j} letter={letter} status={status} />
      ))}
    </div>
  ))

  if (showCurrentRow && rows.length < maxGuesses) {
    rows.push(
      // Changing `key` remounts the row, which replays the shake animation
      <div
        className={`board-row${shakeKey > 0 ? ' board-row--shake' : ''}`}
        key={`current-${shakeKey}`}
        role="group"
        aria-label="Current guess"
      >
        {Array.from({ length: wordLength }, (_, j) => (
          <Tile key={j} letter={current[j]} />
        ))}
      </div>,
    )
  }

  while (rows.length < maxGuesses) {
    rows.push(
      <div className="board-row" key={`empty-${rows.length}`} aria-hidden="true">
        {Array.from({ length: wordLength }, (_, j) => (
          <Tile key={j} />
        ))}
      </div>,
    )
  }

  return (
    <div className="board" style={{ '--cols': wordLength }}>
      {rows}
    </div>
  )
}

export default Board
