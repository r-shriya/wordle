import { useState } from 'react'
import { useNavigate } from 'react-router'
import { createGame } from '../api'

const WORD_LENGTHS = [5, 6, 7, 8]

function HomePage() {
  const navigate = useNavigate()
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState(null)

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

      {/* The list of your games is added in Phase 7 */}
    </section>
  )
}

export default HomePage
