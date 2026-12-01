/**
 * One letter square. `status` is 'correct' | 'present' | 'absent' once a guess
 * is scored, or undefined for the row being typed and empty rows.
 */
function Tile({ letter = '', status }) {
  const classes = ['tile']
  if (status) classes.push(`tile--${status}`)
  else if (letter) classes.push('tile--filled')

  return (
    <div className={classes.join(' ')} aria-label={status ? `${letter} ${status}` : letter || 'empty'}>
      {letter}
    </div>
  )
}

export default Tile
