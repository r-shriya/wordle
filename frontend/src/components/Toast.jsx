import { useEffect } from 'react'

/** A short message that removes itself after `duration` ms. */
function Toast({ message, onDone, duration = 2000 }) {
  useEffect(() => {
    const timer = setTimeout(onDone, duration)
    return () => clearTimeout(timer)
  }, [onDone, duration])

  return <div className="toast">{message}</div>
}

export default Toast
