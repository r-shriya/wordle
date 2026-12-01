import { useCallback, useEffect, useReducer, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { createGame, getGame, submitGuess } from '../api'
import Board from '../components/Board.jsx'
import EndBanner from '../components/EndBanner.jsx'
import Keyboard from '../components/Keyboard.jsx'
import Toast from '../components/Toast.jsx'
import { initialInputState, inputReducer, interpretKey } from '../game/input'
import { keyboardStatuses } from '../game/keyboard'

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

  return <GameView game={game} onGameUpdate={setGame} />
}

function GameView({ game, onGameUpdate }) {
  const [input, dispatch] = useReducer(inputReducer, initialInputState)
  const [toast, setToast] = useState(null) // { message, id }
  // A ref updates instantly, unlike state, so two fast Enter presses
  // can't both start a request before React re-renders.
  const submittingRef = useRef(false)

  const inProgress = game.status === 'in_progress'
  const navigate = useNavigate()
  const [startingNext, setStartingNext] = useState(false)

  async function playAgain() {
    setStartingNext(true)
    try {
      const next = await createGame(game.word_length)
      navigate(`/games/${next.id}`)
    } catch (err) {
      showToast(err.message)
      setStartingNext(false)
    }
  }

  const showToast = useCallback((message) => setToast({ message, id: Date.now() }), [])
  const hideToast = useCallback(() => setToast(null), [])

  const submit = useCallback(async () => {
    if (submittingRef.current) return
    if (input.current.length < game.word_length) {
      dispatch({ type: 'reject' })
      showToast('Not enough letters')
      return
    }
    submittingRef.current = true
    dispatch({ type: 'submitStart' })
    try {
      const updated = await submitGuess(game.id, input.current)
      dispatch({ type: 'submitSuccess' })
      onGameUpdate(updated)
    } catch (err) {
      dispatch({ type: 'submitFailure' })
      showToast(err.message)
    } finally {
      submittingRef.current = false
    }
  }, [input, game.id, game.word_length, onGameUpdate, showToast])

  const handleKey = useCallback(
    (key) => {
      if (!inProgress) return
      const action = interpretKey(key)
      if (!action) return
      if (action.type === 'letter') {
        dispatch({ type: 'add', letter: action.letter, wordLength: game.word_length })
      } else if (action.type === 'backspace') {
        dispatch({ type: 'remove' })
      } else {
        submit()
      }
    },
    [inProgress, game.word_length, submit],
  )

  // Physical keyboard
  useEffect(() => {
    function onKeyDown(event) {
      if (event.ctrlKey || event.metaKey || event.altKey) return // leave shortcuts like Cmd+R alone
      if (interpretKey(event.key)) event.preventDefault()
      handleKey(event.key)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [handleKey])

  return (
    <section className="page game">
      <div className="game-topbar">
        <Link to="/">← All games</Link>
        <span className="muted">
          {game.word_length} letters · {game.guesses_remaining} guesses left
        </span>
      </div>

      <div className="toast-region" role="status" aria-live="polite">
        {toast && <Toast key={toast.id} message={toast.message} onDone={hideToast} />}
      </div>

      <Board
        wordLength={game.word_length}
        maxGuesses={game.max_guesses}
        guesses={game.guesses}
        current={input.current}
        showCurrentRow={inProgress}
        shakeKey={input.rejections}
      />

      {!inProgress && <EndBanner game={game} onPlayAgain={playAgain} starting={startingNext} />}

      <Keyboard
        statuses={keyboardStatuses(game.guesses)}
        onKey={handleKey}
        disabled={!inProgress || input.submitting}
      />
    </section>
  )
}

export default GamePage
