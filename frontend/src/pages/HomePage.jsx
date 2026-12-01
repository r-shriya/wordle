import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { createGame, listGames } from '../api'
import GameList from '../components/GameList.jsx'

const WORD_LENGTHS = [5, 6, 7, 8]

function HomePage() {
  const navigate = useNavigate()
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState(null)
  const [games, setGames] = useState(null) // null while loading
  const [listError, setListError] = useState(null)

  useEffect(() => {
    let ignore = false
    listGames()
      .then((data) => !ignore && setGames(data))
      .catch((err) => !ignore && setListError(err.message))
    return () => {
      ignore = true
    }
  }, [])

  async function startGame(wordLength) {
    setCreating(true)
    setError(null)
    try {
      const game = await createGame(wordLength)
      navigate(`/games/${game.id}`)
    } catch (err) {
      setError(err.message)
      setCreating(false)
    }
  }

  return (
    <section className="page">
      <h2>New game</h2>
      <p className="muted">Pick a word length. You get one more guess than the number of letters.</p>
      <div className="length-picker">
        {WORD_LENGTHS.map((length) => (
          <button
            key={length}
            type="button"
            className="length-button"
            disabled={creating}
            onClick={() => startGame(length)}
          >
            {length} letters
          </button>
        ))}
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      <h2>Your games</h2>
      {listError ? (
        <p className="error" role="alert">
          {listError}
        </p>
      ) : games === null ? (
        <p className="muted">Loading games…</p>
      ) : (
        <GameList games={games} />
      )}
    </section>
  )
}

export default HomePage
