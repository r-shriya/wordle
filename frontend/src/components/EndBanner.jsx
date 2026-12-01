import { Link } from 'react-router'
import { resultMessage } from '../game/summary'

/** Shown below the board once a game is won or lost. */
function EndBanner({ game, onPlayAgain, starting }) {
  return (
    <div className={`end-banner end-banner--${game.status}`} role="status">
      <p className="end-banner-message">{resultMessage(game)}</p>
      <div className="end-banner-actions">
        <button type="button" className="primary-button" onClick={onPlayAgain} disabled={starting}>
          Play again ({game.word_length} letters)
        </button>
        <Link to="/">All games</Link>
      </div>
    </div>
  )
}

export default EndBanner
