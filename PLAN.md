# Implementation Plan & Design Decisions

This document tracks the build plan and the design decisions made in each phase, with the reasoning behind them.

## Phases

| Phase | Scope | Status |
|---|---|---|
| 0. Setup | Dev environment, test tooling, this plan | Done |
| 1. Scoring logic | `score_guess` (incl. duplicate letters), game status rules | Done |
| 2. Word lists | Answer + allowed-guess lists for 5–8 letters, validation | Not started |
| 3. Storage | SQLite persistence for games and guesses | Not started |
| 4. API | REST endpoints, error handling, API tests | Not started |
| 5. Frontend foundation | API client, routing, cleanup of template | Not started |
| 6. Game screen | Board, input handling, on-screen + physical keyboard | Not started |
| 7. Multiple games & end states | New game picker, game list, win/loss, errors | Not started |
| 8. Polish & submission | Responsive layout, Docker check, final README | Not started |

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
