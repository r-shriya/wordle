import { KEYBOARD_ROWS } from '../game/keyboard'
import './Keyboard.css'

const LABELS = { Enter: 'Enter', Backspace: '⌫' }

/** On-screen keyboard. Keys are colored by the best status each letter has received. */
function Keyboard({ statuses, onKey, disabled }) {
  function handleClick(event, key) {
    // Drop focus so a later physical Enter doesn't also "click" this button
    event.currentTarget.blur()
    onKey(key)
  }

  return (
    <div className="keyboard" aria-label="Keyboard">
      {KEYBOARD_ROWS.map((row, i) => (
        <div className="keyboard-row" key={i}>
          {row.map((key) => {
            const status = statuses[key]
            const wide = key.length > 1
            return (
              <button
                key={key}
                type="button"
                className={`key${wide ? ' key--wide' : ''}${status ? ` key--${status}` : ''}`}
                aria-label={key === 'Backspace' ? 'Backspace' : status ? `${key} ${status}` : key}
                disabled={disabled}
                onClick={(event) => handleClick(event, key)}
              >
                {LABELS[key] ?? key}
              </button>
            )
          })}
        </div>
      ))}
    </div>
  )
}

export default Keyboard
