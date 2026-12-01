import { Link } from 'react-router'

function NotFoundPage() {
  return (
    <section className="page">
      <h2>Page not found</h2>
      <Link to="/">← Back to all games</Link>
    </section>
  )
}

export default NotFoundPage
