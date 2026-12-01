# Wordle

A full-stack Wordle game with a **FastAPI** backend and a **React** frontend.

- **Play as many games as you like.** Start new games, leave them, and come back later. Every game has its own URL.
- **Choose the word length:** 5 to 8 letters, always with one more guess than letters (7 letters = 8 guesses).
- Type with your **physical keyboard** or the **on-screen keyboard**, see green / yellow / gray feedback, and keep a history of every game you've played.

Design decisions, trade-offs, and how AI was used to build this are documented in **[PLAN.md](PLAN.md)**.

---

## Quick start

Choose **one** option:

- **Already have Docker Desktop?** Use **Option A**. One command starts everything.
- **No Docker, or already have Python and Node installed?** Use **Option B**.

### Option A: Docker (recommended, one command)

Docker runs the backend and frontend in pre-configured containers, so you
don't need to install Python or Node yourself.

**You need:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and **open** (it should say *Engine running*). Nothing else.

```bash
git clone https://github.com/r-shriya/wordle.git
cd wordle
docker compose up --build
```

The first build takes a minute or two; later starts take seconds. The output
mixes logs from both containers. Once it stops scrolling, open:

- **The game:** http://localhost:5173
- **Interactive API docs:** http://localhost:8000/docs

**It worked if** the game page shows **WORDLE** with four buttons (*5 letters* to *8 letters*).

To stop, press **Ctrl + C**, then run `docker compose down`.

To run in the background instead, use `docker compose up -d --build` (stop with `docker compose down`).

### Option B: Run manually (no Docker)

**You need:** [Python 3.12+](https://www.python.org/downloads/) and [Node.js 22](https://nodejs.org/) (Node 20.19+ also works).

The backend and frontend are two separate servers, so use **two terminal
windows or tabs**. Each server keeps running in its terminal; to run other
commands, open another terminal (or stop the server with **Ctrl + C** first).

**Terminal 1: backend**

```bash
git clone https://github.com/r-shriya/wordle.git
cd wordle/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

On **Windows**, use `python -m venv .venv` (or `py -m venv .venv`) and
`.venv\Scripts\activate` instead of the `python3` and `source` lines.

**It worked if** the last line says `Application startup complete.`

**Terminal 2: frontend.** Open a new terminal and go to the `frontend` folder
of the project you just cloned:

```bash
cd path/to/wordle/frontend     # e.g. cd wordle/frontend if you're in the folder you cloned into
npm install
npm run dev
```

**It worked if** it prints `Local: http://localhost:5173/`. Open that link: you
should see **WORDLE** with four buttons (*5 letters* to *8 letters*).

---

## How to play

1. On the home page, pick a word length (**5, 6, 7, or 8 letters**).
2. Type a guess and press **Enter**. Use **Backspace** to delete.
3. Each letter turns:
   - **green**: right letter, right spot
   - **yellow**: in the word, but in a different spot
   - **gray**: not in the word (or no more copies of it)
4. Guesses must be real words. An invalid guess shakes the row, shows a message, and **doesn't use up a turn**.
5. Solve it within *letters + 1* guesses. When the game ends, the answer is shown, with a **Play again** button.

The home page lists your games under **Continue playing** and **Finished**. Click any game to resume or review it. Games are saved in a local SQLite database (`backend/data/wordle.db`), so they survive restarts.

---

## Running the tests

Tests run automatically on every push via GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)).

**Backend:** 118 tests covering scoring, word lists, storage, and the HTTP API.

```bash
cd backend
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
```

These commands use the virtualenv from Option B. If you used Docker, create it
first: `python3 -m venv .venv` inside `backend/`.

**Frontend:** 46 tests covering the API client, input rules, keyboard colors, and game list text. Plus lint.

```bash
cd frontend
npm test
npm run lint
```

---

## API reference

Base URL: `http://localhost:8000`. Interactive docs at `/docs`.

| Method & path | Body | Returns |
|---|---|---|
| `POST /games` | `{"word_length": 5-8}` (optional, default 5) | `201` new game state |
| `GET /games` | | List of game summaries, newest first |
| `GET /games/{id}` | | Full game state |
| `POST /games/{id}/guesses` | `{"guess": "crane"}` | Updated game state with per-letter feedback |

Example game state after one guess:

```json
{
  "id": "3c239cc6-c2d2-4ed2-b416-71c3aa4877a4",
  "word_length": 5,
  "max_guesses": 6,
  "guesses_remaining": 5,
  "status": "in_progress",
  "guesses": [
    {
      "word": "CRANE",
      "feedback": [
        { "letter": "C", "status": "absent" },
        { "letter": "R", "status": "present" },
        { "letter": "A", "status": "correct" },
        { "letter": "N", "status": "absent" },
        { "letter": "E", "status": "absent" }
      ]
    }
  ],
  "answer": null,
  "created_at": "2026-12-01T00:07:49.882397Z"
}
```

- `status` per letter: `correct` (green), `present` (yellow), `absent` (gray).
- `answer` is `null` until the game is `won` or `lost`.
- Errors always return `{"detail": "readable message"}` with:
  - `404`: unknown game
  - `409`: game is already over, or another guess for the same game arrived at the same moment (retry)
  - `422`: invalid word length or guess (e.g. `"Not in word list"`)

---

## Configuration

| Setting | Where | Default |
|---|---|---|
| `DATABASE_URL` | backend environment variable | SQLite file at `backend/data/wordle.db` |
| `VITE_API_URL` | `frontend/.env.local` (restart `npm run dev` after changing) | `http://localhost:8000` |

---

## Project structure

```
├── backend/                    FastAPI app
│   ├── main.py                 App setup, CORS, error → HTTP status mapping
│   ├── routes.py               HTTP endpoints (thin)
│   ├── services.py             Game rules + persistence (create, guess, list)
│   ├── game_logic.py           Pure rules: scoring, N+1 guesses, win/loss
│   ├── words.py                Word validation and answer selection
│   ├── models.py               Database tables (SQLModel)
│   ├── schemas.py              API request/response shapes
│   ├── db.py                   Database connection
│   ├── words/                  Generated word lists (5–8 letters)
│   ├── scripts/                Word list generator + answer exclusions
│   └── tests/                  pytest suite
├── frontend/                   React app (Vite)
│   └── src/
│       ├── api.js              All backend calls
│       ├── pages/              Home, Game, Not found
│       ├── components/         Board, Tile, Keyboard, GameList, EndBanner, Toast
│       └── game/               Pure, tested logic (input, keyboard, summaries)
├── docker-compose.yml          Runs backend + frontend
├── PLAN.md                     Design decisions and how AI was used
└── .github/workflows/ci.yml    Tests on every push
```

### Regenerating the word lists (optional)

The lists in `backend/words/` are generated from the public-domain
[ENABLE word list](https://github.com/dolph/dictionary) and committed, so the app
needs no network access. To rebuild them:

```bash
cd backend
source .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/build_word_lists.py
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Page shows **"Could not reach the server. Is the backend running?"** | Start the backend (Option B, terminal 1) or check `docker compose ps`. |
| **`Address already in use`** / port 8000 or 5173 busy | Another copy is running. Stop it (Ctrl + C, or `docker compose down`) before starting a new one. |
| **`docker: command not found`** | Open Docker Desktop and wait until it says *Engine running*, then open a new terminal. |
| A command typed into a terminal does nothing, or appears mixed into server logs | That terminal is running a server. Open a new terminal for other commands. |
| `pip install` fails | Check `python3 --version` (Windows: `python --version`) is 3.12 or newer. |
| `npm run dev` fails | Check `node --version` is 22 (or 20.19+). |

---

<details>
<summary><strong>Original assignment</strong></summary>

### Background

Wordle is a simple game in which you have to guess a five-letter word. You get six guesses, learning a little more information with each guess, and eventually narrow your guesses down to find the answer.

### Rules

1. Letters that are in the answer and in the right place turn green.
2. Letters that are in the answer but in the wrong place turn yellow.
3. Letters that are not in the answer turn gray.
4. Answers are never plural.
5. Letters can appear more than once. So if your guess includes two of one letter, they may both turn yellow, both turn green, or one could be yellow and the other green.
6. Each guess must be a valid word in Wordle's dictionary. You can't guess ABCDE, for instance.
7. You do not have to include correct letters in subsequent guesses.
8. You have six guesses to solve the Wordle.

### Goal

Design and build a full stack Wordle application with both a REST API backend and a React frontend, with two differences from the original:

1. **Multiple Games**: The user can create and play as many games as they want.
2. **Configurable Word Length**: 5 to 8 letters, always with N+1 turns (e.g. 7 letters → 8 turns).

**Backend:** a REST API for creating a game (word length 5–8), submitting guesses and receiving green/yellow/gray feedback, retrieving game state, and validating that guesses are real words, with appropriate data storage for game state.

**Frontend:** a React UI to start a new game with a selected word length, enter guesses via an on-screen or physical keyboard, see feedback for each guess, view guess history for the current game, and see when the game is won or lost.

**Use of AI is allowed and encouraged for this assessment.**

</details>
