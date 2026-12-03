"""The local app: the HTTP API around `answer()` and the ask page.

Start: `make app` (uvicorn on 127.0.0.1 only, PLAN.md R-15). The contract is in
ARCHITECTURE.md §2.25 and §2.26.
"""

from __future__ import annotations

import csv
from typing import Literal

import anthropic
import openai
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from ragdemo import pipeline
from ragdemo.contract import (
    DEFAULT_VERSION,
    AnswerFunction,
    AnswerInputError,
    AnswerResult,
    ContractError,
    check_result,
)
from ragdemo.costs import CostsError
from ragdemo.files import REPO_ROOT
from ragdemo.generate.baseline import GenerateError
from ragdemo.index.embed import EmbedError
from ragdemo.ingest.manifest import MANIFEST_CSV
from ragdemo.settings import SettingsError


class AppError(Exception):
    """A file of the app is missing. The text starts with `app: `."""


class Question(BaseModel):
    """The body of `POST /ask`. `answer()` checks the question and the version."""

    question: str
    region: Literal["GB", "NI"] | None = None
    version: str = DEFAULT_VERSION


def create(answer: AnswerFunction = pipeline.answer) -> FastAPI:
    """The app that serves `answer` (uvicorn: `ragdemo.app:create --factory`)."""
    api = FastAPI(title="ragdemo")
    api.add_exception_handler(AnswerInputError, _input_error)
    for error in (
        SettingsError,
        CostsError,
        EmbedError,
        GenerateError,
        ContractError,
        AppError,
    ):
        api.add_exception_handler(error, _pipeline_error)
    for error in (openai.APIError, anthropic.APIError):
        api.add_exception_handler(error, _provider_error)

    @api.post("/ask", response_model=AnswerResult)
    def ask(body: Question) -> AnswerResult:
        return check_result(answer(body.question, body.region, body.version))

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @api.get("/pages")
    def pages() -> dict[str, dict[str, str]]:
        if not MANIFEST_CSV.is_file():
            raise AppError("app: data/manifest.csv: file not found")
        with MANIFEST_CSV.open(encoding="utf-8", newline="") as file:
            return {
                row["url"]: {"title": row["title"], "region": row["region"]}
                for row in csv.DictReader(file)
            }

    @api.get("/")
    def page() -> FileResponse:
        return FileResponse(REPO_ROOT / "app" / "index.html")

    return api


def _input_error(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=422)


def _pipeline_error(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=502)


def _provider_error(request: Request, error: Exception) -> JSONResponse:
    kind = type(error)
    detail = f"{kind.__module__.split('.')[0]}: {kind.__name__}: {error}"
    return JSONResponse({"detail": detail}, status_code=502)
