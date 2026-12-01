# Implementation Plan & Design Decisions

This document tracks the build plan, the design decisions made in each phase
with the reasoning behind them, and [how AI was used](#how-ai-was-used) to
build the project. For setup and usage, see [README.md](README.md).

## Phases

| Phase | Scope | Status |
|---|---|---|
| 0. Setup | Dev environment, test tooling, this plan | Done |
| 1. Scoring logic | `score_guess` (incl. duplicate letters), game status rules | Done |
| 2. Word lists | Answer + allowed-guess lists for 5–8 letters, validation | Done |
| 3. Storage | SQLite persistence for games and guesses | Done |
| 4. API | REST endpoints, error handling, API tests | Done |
| 5. Frontend foundation | API client, routing, cleanup of template | Done |
| 6. Game screen | Board, input handling, on-screen + physical keyboard | Done |
| 7. Multiple games & end states | New game picker, game list, win/loss, errors | Done |
| 8. Polish & submission | CI, full-app Docker setup, final README | Done |

## Decisions

### Phase 0 — Setup

**Local virtualenv for development, Docker kept working for reviewers.**
A local venv gives a fast edit/test loop. The provided Docker setup remains the
primary way to run the app and will be verified before submission.

**Test-only dependencies live in `backend/requirements-dev.txt`.**
It includes `requirements.txt` and adds `pytest` and `httpx` (required by FastAPI's
`TestClient`). The Docker image installs only `requirements.txt`, so it stays lean
and contains only what the app needs at runtime.

**Design decisions are recorded here, per phase.**
`README.md` is reserved for how to run and use the app.

### Phase 1 — Scoring logic

**Scoring happens on the server.** The answer never needs to reach the browser,
so players can't read it from network traffic, and there's one source of truth
for the rules.

**Rules live in `backend/game_logic.py` as pure functions** (no FastAPI or
database imports). The riskiest logic can be tested in milliseconds without a
server.

**Feedback states are `correct` / `present` / `absent`, not colors.** The API
describes meaning; the frontend chooses colors. A colorblind theme would need no
backend change.

**Repeated letters use a two-pass algorithm.** Pass 1 marks exact matches and
consumes those letters. Pass 2 assigns `present` left to right only while unused
copies of the letter remain. This satisfies rule 5 and avoids the common bug
where an earlier yellow "steals" a letter that a later green needs
(e.g. guess `EERIE` vs answer `ABIDE`).

**The N+1 rule is defined once, in `max_guesses(word_length)`.** Game status is
`won` if the latest guess matches the answer (checked before the loss rule, so a
correct final guess wins), `lost` once `max_guesses` is reached, otherwise
`in_progress`.

**Tests were written before each implementation** (see commit history).

### Phase 2 — Word lists

**Source: the public-domain ENABLE word list**, used by many word games. It is
modern and contains no capitalised proper nouns. A live dictionary API was
rejected: it adds latency, rate limits, flaky tests, and a hard runtime
dependency.

**Lists are generated once and committed** (`backend/words/`). The generator,
`backend/scripts/build_word_lists.py`, is committed too so the lists are
reproducible. The app needs no network access and no extra runtime packages.

**Two lists per length.** *Allowed guesses* = every ENABLE word of that length
(plurals included — guessing a plural is legal). *Answers* = a curated subset:
1. **Common words only:** `wordfreq` Zipf frequency ≥ 3.5 (≈ 3 per million
   words). 3.0 let in obscure/crude words; 4.0 cut variety roughly in half.
2. **No plurals (rule 4):** a word ending in S (not SS) is dropped if its
   singular is a word: CRANE**S**, BOX**ES**, BERR**IES**, KNI**VES**/WOL**VES**.
3. **Exclusions** (`answer_exclusions.txt`): profanity and slurs, and words
   whose everyday meaning is a proper name (PARIS, TEXAS, HENRY…). These can
   still be guessed; they just never become answers.

Words ending in -ED / -ING are kept as answers; the README only forbids plurals.
Result: 1,266–1,567 answers and 8,636–28,420 allowed guesses per length.

**No repeated answers until the pool runs out.** The original Wordle never
repeated an answer (2021 – Feb 2026); since 2 Feb 2026 the NYT reuses old
answers because its list was running out after four years of daily puzzles.
Our pool is far from exhausted, and players can start games back-to-back, so
pure random picks would repeat after ~40 games of one length. New games skip
answers already used; once all are used, repeats are allowed.

**Randomness is injectable.** `random_answer(length, exclude, rng)` takes an
optional `random.Random`, so tests get reproducible answers without patching.

### Phase 3 — Storage

**SQLite via SQLModel.** Games must survive restarts (the dev server's
`--reload` restarts on every save, wiping any in-memory store). SQLite is a
single file with no extra service; SQLModel (by FastAPI's author) maps tables
to typed Python classes. Postgres would be the next step for multi-instance
deployment — only `DATABASE_URL` and the driver would change.

**Database file at `backend/data/wordle.db`, gitignored.** It sits inside the
folder Docker mounts, so data survives container rebuilds. Override with the
`DATABASE_URL` environment variable.

**Two tables: `games` and `guesses`.** Guesses are rows with a `position`,
returned in order via the relationship. Only raw facts are stored (answer,
guessed words); feedback and max guesses are derived, so they can't go stale.
Status *is* stored so "list in-progress games" is a simple query.

**UUID game ids.** There is no login, so unguessable ids are what stop
someone from enumerating `/games/1`, `/games/2`… and reading other games.

**Integrity enforced by the database.** A unique `(game_id, position)`
constraint blocks a double-submitted guess from creating two "guess #3" rows.
SQLite foreign keys are switched on explicitly (they are off by default).

**A service layer (`services.py`) owns the game rules.** `create_game`,
`get_game`, `list_games`, `submit_guess` raise domain errors
(`GameNotFoundError`, `GameOverError`, `InvalidGuessError`,
`InvalidWordLengthError`); the API maps them to HTTP codes. Rules are tested
without HTTP. Invalid guesses are rejected before anything is saved, so they
never use a turn. Repeating an earlier guess is allowed, as in the original game.

**`list_games` returns all games, newest first**, so both in-progress and
finished games appear in history.

### Phase 4 — API

**Resource-oriented REST.** `POST /games`, `GET /games`, `GET /games/{id}`,
`POST /games/{id}/guesses`. A guess is a new thing created under a game, so it
is a `POST` to a sub-collection (not a `PATCH` of the game).

**Layering:** `routes.py` (HTTP only) → `services.py` (rules, persistence) →
`game_logic.py` (pure rules). `schemas.py` defines the public JSON, separate
from the database tables, so the API can hide fields and add derived ones.

**Guess responses return the full game state** — the same shape as
`GET /games/{id}`. The client replaces its state with each response, so client
and server can't drift apart.

**Feedback is a list of `{letter, status}` objects**, mapping one-to-one onto
UI tiles. Statuses are `correct` / `present` / `absent` (Phase 1).

**The answer is `null` until the game is won or lost**, then revealed, so it
can't be read from network traffic mid-game but losers still learn the word.

**The game list returns summaries** (status, guesses used, etc.), not full
boards: what a list row needs, without re-scoring every guess of every game.

**Status codes:** `201` game created · `404` unknown or malformed game id · `409` guess on a
finished game, or a guess that lost a race with a simultaneous guess on the
same game (both conflict with the game's state) · `422` bad word length,
non-letters, wrong-length guess, or "Not in word list". Invalid guesses never
use a turn.

**Every error body is `{"detail": "<readable message>"}`.** FastAPI's own
validation errors (a list of objects) are flattened into one sentence, so the
frontend can always display `detail` directly.

**`POST /games` defaults to 5 letters** when no body is sent.

**Timestamps are returned as UTC** (`...Z`). SQLite drops timezone info, so
it is re-attached when building responses.

**Tests never touch the real database (backend):** `conftest.py` sets
`DATABASE_URL=sqlite://` before the app is imported, and API tests override
the session dependency with a fresh in-memory database.

### Phase 5 — Frontend foundation

**React Router with `/` (home) and `/games/:id` (a game).** Every game has its
own URL, so refreshing keeps your place, the back button works, and games can
be bookmarked — making the "multiple games" feature visible. Unknown paths
show a "Page not found" page; unknown game ids show "Game not found".

**New games start from the home page**, above the game list (Phase 7). The
game page stays focused on playing.

**One API module (`src/api.js`).** The base URL comes from `VITE_API_URL`
(default `http://localhost:8000`). Failures throw `ApiError` with a message
that is safe to display (the backend's `detail`) and the HTTP status, so the UI
can treat 404 differently from 422. A network failure becomes "Could not reach
the server. Is the backend running?".

**Plain CSS with CSS variables.** No styling dependency. Colors are defined
once in `index.css` (with a dark-mode variant); the board will use CSS Grid
sized by word length. The green/yellow/gray shades are our own, not copied
from the original game.

**Vitest for frontend logic** (API client now; input and keyboard logic in
Phase 6). Visual behaviour is verified by playing the game.

**Navigating between games remounts the game page** (`key={id}`), so no
state from the previous game can leak into the next one.

### Phase 6 — Game screen

**Typing rules live in a pure reducer** (`src/game/input.js`): add a letter
(ignored when the row is full), backspace, lock input while a guess is in
flight, clear the row on success. Unit tested with Vitest; components only
dispatch actions.

**Rejected guesses keep their letters, shake the row, and show a toast.** The
player can fix a one-letter typo instead of retyping (matters most for 8-letter
words). "Not enough letters" is caught in the browser without a request; "Not
in word list" comes from the server's `detail` message. The shake is skipped
for users who prefer reduced motion.

**Messages are temporary toasts** in a fixed-height region above the board, so
the layout never jumps; `aria-live` announces them to screen readers.

**The board is one component for every length.** CSS Grid with
`repeat(var(--cols), 1fr)`; tiles are square (`aspect-ratio`) and shrink on
narrow screens, so 8×9 boards fit a phone.

**Keyboard keys show each letter's best status** across all guesses
(green > yellow > gray), computed in the browser from the guess history —
no extra API field needed.

**One input path for both keyboards.** Physical `keydown` and on-screen clicks
go through the same `handleKey`. Safeguards: shortcuts with Cmd/Ctrl/Alt are
ignored (Cmd+R still works); a clicked on-screen key drops focus so a later
physical Enter doesn't press it too; a ref locks submitting for the current
row until the page has re-rendered with the new guess, so a double Enter (or
holding Enter) can't send the same guess twice (see Phase 8 for how this was
found to need strengthening).

**The server stays the source of truth.** After each guess the page replaces
its game state with the server's response; the only client-owned state is the
row being typed.

### Phase 7 — Multiple games & end states

**The home page lists every game in two sections:** "Continue playing"
(in progress) and "Finished" (with result and answer), each newest first, with
a local date/time. Unfinished games stay easy to find; finished ones act as
history. Rows link to `/games/:id`, so any game can be resumed.

**A finished game shows a banner between the board and the keyboard**, not a
modal, so the completed board stays visible and there is nothing to dismiss.
It shows the result ("You got it in 4/6!", or "The word was MARKET." on a
loss) and is announced to screen readers.

**"Play again" starts a new game with the same word length** in one click;
"All games" returns home to pick a different length. The button is disabled
while the game is being created to prevent duplicates.

**Text and grouping are pure, tested helpers** (`src/game/summary.js`), so
the components only render.

### Phase 8 — Polish & submission

**Two ways to run the app, both documented.** *Docker* (`docker compose up
--build`) needs only Docker Desktop and starts the backend **and** frontend —
the starter only containerised the backend, so reviewers would still have
needed Node. *Manual* (Python + Node, two terminals) stays in the README for
anyone without Docker. Both were verified on a clean build.

**The frontend container runs the Vite dev server** with the source mounted,
matching the backend's `--reload` setup, so both containers hot-reload. A
production deployment would instead build static files (`npm run build`) and
serve them from a web server.

**Images contain only what they need.** `.dockerignore` files keep the local
virtualenv, `node_modules` (macOS binaries would break on Linux), and the local
game database out of the images.

**Continuous integration with GitHub Actions** runs the backend tests on
Python 3.12 (the Docker image's version; development used 3.13) and frontend
lint, tests, and production build on Node 22, on every push. Reviewers can see
the tests pass without running anything.

**Edge-case testing against the running Docker app.** A script exercised 56
cases over real HTTP: word-length boundaries and wrong types, malformed JSON,
case/whitespace, non-English letters, emoji, SQL-injection and HTML strings,
10,000-character guesses, winning on the last guess, losing, guessing after
the end, answer secrecy, odd id formats, CORS from an unknown site, no repeated
answers across 60 games, simultaneous guesses, and data surviving a container
restart. It found one real bug (below); all 56 cases now pass.

**Simultaneous guesses return 409, not 500.** Two requests for the same game
at the same moment (two tabs, or a script) both tried to save guess #N. The
unique `(game_id, position)` constraint already kept the data correct, but the
rejected request crashed with a 500. `submit_guess` now rolls back and raises
`ConcurrentGuessError` → 409 "Another guess was submitted at the same time.
Please try again." A regression test reproduces the race with two sessions.

**Automated browser testing in real Chrome.** A Playwright script played the
app like a user: 53 checks covering the empty home page, physical and
on-screen typing, rejected guesses (toast, shake, letters kept, no turn used),
key colors, refresh, winning on guess 4, losing, Play again, the two-section
game list, back button, not-found pages, an 8-letter board on a 375px phone
(no sideways scrolling, every key fits, tiles stay square), dark mode, and no
JavaScript errors. It found that a rapid double Enter could still submit a
guess twice when the server replied before React re-rendered; the submit lock
now holds until the new guess is on screen. Reviewing its screenshots also
showed that in dark mode, eliminated (gray) keys were *lighter* than untried
keys, so they stood out instead of receding; the dark palette was corrected.

**README rewritten for someone running the app for the first time:** quick
start (Docker or manual), how to play, tests, API reference with an example,
configuration, project structure, and troubleshooting. The original assignment
is kept in a collapsible section.

---

## How AI was used

The assessment encouraged AI use. This project was built with **Claude Code**
(an AI coding assistant) in a deliberately structured way: **I made the
decisions; the AI proposed options, wrote code in small steps, and explained
it; I reviewed and tested every phase before it was pushed.**

### The workflow

1. **Plan first.** Before any code, the AI walked through every design decision
   in the project (scoring location, storage, IDs, API shape, routing, styling…)
   with the options and trade-offs for each. The phase plan above came out of
   that discussion.
2. **Decide at each step.** At the start of each phase or step, the AI asked
   me the decisions that step depended on, with a recommendation and the
   trade-offs. Nothing was decided silently; each decision is recorded in the
   phase sections above.
3. **Tests before code.** For every piece of logic, the AI wrote tests first,
   I checked the expected values by hand (for example the duplicate-letter
   scoring cases), the tests were committed failing, and then the
   implementation was written to pass them. The commit history shows this
   order: 10 `test(...)` commits each precede the code they test.
4. **Small, explained commits.** Each step was committed separately with the
   phase in the message (e.g. `feat(phase 3): ...`), and the AI explained what
   every new file and change did.
5. **Human verification at the end of every phase.** I ran the tests and
   followed a manual checklist in the browser and API docs (including phone-width
   layouts and error cases) before approving a push. The AI also checked each
   phase against the README requirements.

### Where I changed or questioned the AI's recommendations

Most recommendations were accepted after discussing the trade-offs. These are
the places where my input changed the outcome:

| Topic | AI recommended | What I decided, and why |
|---|---|---|
| Where design notes live | A "Design" section in the README | A separate `PLAN.md`, updated every phase, so the README stays focused on running and using the app. |
| Scoring tests | 9 cases, none with 8-letter duplicates | I asked for **8-letter cases with duplicate letters** too, since longer words are where repeated letters are most common. Two were added (`BALLOONS`/`BALLROOM`, `COOKBOOK`/`BOOKSHOP`). |
| Repeated answers | Not raised; plain random choice | I asked the AI to **research what the real game does** first. Wordle never repeated answers until Feb 2026, when the NYT began reusing them because the list was running out. Our list is far from exhausted and games can be played back-to-back, so we chose **no repeats until every answer has been used**. |
| Answers ending in -ED / -ING | Exclude them | **Kept.** The assignment only forbids plurals, and they keep the answer pool larger. |
| Frontend in Docker | Offered as an optional extra | I asked for an explanation of **how this affects whoever follows the README** on a different machine before deciding. Result: support both paths (Docker and manual) so it works whether or not a reviewer has Docker. |
| Repository setup | Began setup directly in the cloned template | I had the first setup attempt **reverted** and the untouched starter pushed to my own repository first, so the history shows a clean starting point. |
| Documenting AI use | A section in the README | This section, in `PLAN.md`, alongside the design decisions. |

### Problems caught by review and testing

AI-written code was not accepted on trust. These issues were found and fixed
during the process:

| Found by | Problem | Fix |
|---|---|---|
| Inspecting the generated word lists | A plural (`KNIVES`) and proper names (`PARIS`, `TEXAS`, `JONES`…) had become possible answers. | Added the `-VES` plural rule with tests, and an answer-exclusions list (names, profanity). |
| My browser testing | Visiting `/games/abc` showed a technical message (`game_id: Input should be a valid UUID`). | A malformed id now returns 404 "not found" like any unknown game; tests updated. |
| AI self-review before testing | After a rejected guess, the *next* row would have shaken after a valid submit. | Reset the rejection count on success; regression test added. |
| Writing the response schemas | SQLite drops timezones, so timestamps would have been shown in the wrong time zone. | Timestamps are re-marked as UTC; test added. |
| Writing the storage tests | SQLite ignores foreign keys by default, so orphaned guesses could be saved. | Foreign keys switched on for every connection; test added. |
| AI, while designing the game page | Two very fast Enter presses could submit the same guess twice. | A ref blocks a second request while one is in flight. |
| Automated browser testing (Chrome via Playwright) I asked for | That guard was incomplete: if the server answered before React re-rendered, a second Enter resent the same word (3 of 40 rapid double-Enters recorded a duplicate guess). | The lock now stays on for that row until the page shows the new guess; 0 of 100 after the fix. |
| Verifying the Docker build | The image included the local virtualenv and game database. | `.dockerignore` excludes them. |
| Edge-case testing I asked for before submitting | Simultaneous guesses on one game returned 500 errors (27 of 40 requests). I had earlier left this out of scope as unlikely; testing proved it real. | Caught the database's duplicate rejection and return 409 with a retry message; regression test added. |

### What the AI did not do

- **Credentials and accounts** stayed with me: GitHub login and token, and the
  Docker Desktop installation.
- **Final approval:** every push to GitHub happened only after I had run the
  tests and the manual checks for that phase.
