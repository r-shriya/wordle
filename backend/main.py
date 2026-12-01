from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from db import create_db_and_tables
from routes import router as games_router
from services import (
    ConcurrentGuessError,
    GameNotFoundError,
    GameOverError,
    InvalidGuessError,
    InvalidWordLengthError,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_db_and_tables()  # runs once when the server starts
    yield


app = FastAPI(title="Wordle API", lifespan=lifespan)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(games_router)


# --- Errors: every error response is {"detail": "<readable message>"} ---

_ERROR_STATUS = {
    GameNotFoundError: status.HTTP_404_NOT_FOUND,
    GameOverError: status.HTTP_409_CONFLICT,
    ConcurrentGuessError: status.HTTP_409_CONFLICT,
    InvalidGuessError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidWordLengthError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


def _domain_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=_ERROR_STATUS[type(exc)], content={"detail": str(exc)})


for _error in _ERROR_STATUS:
    app.add_exception_handler(_error, _domain_error_handler)


@app.exception_handler(RequestValidationError)
def _validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """Flatten FastAPI's list of validation errors into one readable sentence,
    e.g. "word_length: Input should be less than or equal to 8"."""
    messages = []
    for error in exc.errors():
        field = ".".join(str(part) for part in error["loc"] if part not in ("body", "path"))
        messages.append(f"{field}: {error['msg']}" if field else error["msg"])
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": "; ".join(messages)},
    )


@app.get("/")
def read_root():
    return {"message": "Hello World"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}
