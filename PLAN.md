# Implementation Plan & Design Decisions

This document tracks the build plan and the design decisions made in each phase, with the reasoning behind them.

## Phases

| Phase | Scope | Status |
|---|---|---|
| 0. Setup | Dev environment, test tooling, this plan | Done |
| 1. Scoring logic | `score_guess` (incl. duplicate letters), game status rules | Not started |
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
