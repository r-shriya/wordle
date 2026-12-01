import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router'
import { getGame } from '../api'

function GamePage() {
  const { id } = useParams()
  // key={id}: navigating to a different game remounts the loader with fresh state
  return <GameLoader key={id} id={id} />
}

function GameLoader({ id }) {
  const [game, setGame] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let ignore = false // skip updates if the user navigates away before the response
    getGame(id)
      .then((data) => !ignore && setGame(data))
      .catch((err) => !ignore && setError(err))
    return () => {
      ignore = true
    }
  }, [id])

  if (error) {
    return (
      <section className="page">
        <p className="error" role="alert">
          {error.status === 404 ? 'Game not found.' : error.message}
        </p>
        <Link to="/">← Back to all games</Link>
      </section>
    )
  }

  if (!game) {
    return <p className="muted">Loading game…</p>
  }

  // The board and keyboard are added in Phase 6
  return (
    <section className="page">
      <Link to="/">← All games</Link>
      <p>
        {game.word_length} letters · {game.guesses_remaining} of {game.max_guesses} guesses left ·{' '}
        {game.status.replace('_', ' ')}
      </p>
    </section>
  )
}

export default GamePage
