import { Link } from 'react-router'
import { describeGame, groupGames } from '../game/summary'

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

function GameRow({ game }) {
  return (
    <li>
      <Link to={`/games/${game.id}`} className={`game-row game-row--${game.status}`}>
        <span>{describeGame(game)}</span>
        <span className="muted game-row-date">{dateFormat.format(new Date(game.created_at))}</span>
      </Link>
    </li>
  )
}

/** Home page list: unfinished games first, then finished games as history. */
function GameList({ games }) {
  if (games.length === 0) {
    return <p className="muted">No games yet. Pick a length above to start one.</p>
  }

  const { inProgress, finished } = groupGames(games)
  return (
    <div className="game-list">
      {inProgress.length > 0 && (
        <section>
          <h3>Continue playing</h3>
          <ul>
            {inProgress.map((game) => (
              <GameRow key={game.id} game={game} />
            ))}
          </ul>
        </section>
      )}
      {finished.length > 0 && (
        <section>
          <h3>Finished</h3>
          <ul>
            {finished.map((game) => (
              <GameRow key={game.id} game={game} />
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}

export default GameList
