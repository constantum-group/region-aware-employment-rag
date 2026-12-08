"""The local app: the HTTP API around `answer()` and the ask page.

Start: `make app` (uvicorn on 127.0.0.1 only, PLAN.md R-15). The contract is in
ARCHITECTURE.md §2.25, §2.26, §2.37 (streaming and retries, card RAG 9.5) and
§2.39 (the versions are built one time at the start, card RAG 12.3).
"""

from __future__ import annotations

import csv
import itertools
import json
import logging
import time
from collections.abc import Iterator
from typing import Any, Literal

import anthropic
import openai
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel

from ragdemo import pipeline
from ragdemo.contract import (
    DEFAULT_VERSION,
    AnswerFunction,
    AnswerInputError,
    AnswerResult,
    ContractError,
    StreamFunction,
    check_answer_inputs,
    check_result,
)
from ragdemo.costs import CostsError
from ragdemo.files import REPO_ROOT
from ragdemo.generate.baseline import GenerateError
from ragdemo.index.context import ContextError
from ragdemo.index.embed import EmbedError
from ragdemo.ingest.manifest import MANIFEST_CSV
from ragdemo.retry import AppConfig, Retry
from ragdemo.settings import SettingsError

logger = logging.getLogger(__name__)

PIPELINE_ERRORS = (
    SettingsError,
    CostsError,
    EmbedError,
    GenerateError,
    ContractError,
    ContextError,
)
PROVIDER_ERRORS = (openai.APIError, anthropic.APIError)


class AppError(Exception):
    """A file of the app is missing. The text starts with `app: `."""


class Question(BaseModel):
    """The body of `POST /ask`. `answer()` checks the question and the version."""

    question: str
    region: Literal["GB", "NI"] | None = None
    version: str = DEFAULT_VERSION


def create(
    answer: AnswerFunction | None = None, stream: StreamFunction | None = None
) -> FastAPI:
    """The app that serves `answer` and `stream` (uvicorn: `ragdemo.app:create
    --factory`). With no function: `pipeline.answer` for `/ask` (no retry, as
    the eval), and for `/ask/stream` the versions of `app_versions`, each built
    one time here with the retry of `config/app.yaml` (§2.37, §2.39). The tests
    give fake functions."""
    if answer is None:
        answer = pipeline.answer
    if stream is None:
        # uvicorn sets up only its own loggers; this shows the INFO lines of the
        # app (the parameters and the load time of each version, RULES.md §7).
        logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
        stream = LoadedVersions.build(AppConfig.load().app_versions, Retry.load())
    api = FastAPI(title="ragdemo")
    api.add_exception_handler(AnswerInputError, _input_error)
    for error in (*PIPELINE_ERRORS, AppError):
        api.add_exception_handler(error, _pipeline_error)
    for error in PROVIDER_ERRORS:
        api.add_exception_handler(error, _provider_error)

    @api.post("/ask", response_model=AnswerResult)
    def ask(body: Question) -> AnswerResult:
        return check_result(answer(body.question, body.region, body.version))

    @api.post("/ask/stream")
    def ask_stream(body: Question) -> StreamingResponse:
        events = stream(body.question, body.region, body.version)
        # The first event (the sources) comes before the response starts, so an
        # input, settings, index or embedding error gets its HTTP status.
        first = next(events, None)
        if first is None:
            raise AppError("app: the answer stream gave no event")
        return StreamingResponse(
            _lines(itertools.chain([first], events)),
            media_type="application/x-ndjson",
        )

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


class LoadedVersions:
    """The stream function of the app (ARCHITECTURE.md §2.39, card RAG 12.3): the
    pipeline of each app version is built one time at the start (its index and
    its API clients), not one time for each request. A version that is not
    loaded is an `AnswerInputError` (HTTP 422); there is no build on demand."""

    def __init__(self, pipelines: dict[str, pipeline.Pipeline]) -> None:
        self.pipelines = pipelines

    @classmethod
    def build(cls, versions: list[str], retry: Retry) -> LoadedVersions:
        logger.info("app: app_versions=%s", versions)
        pipelines = {}
        for version in versions:
            start = time.perf_counter()
            pipelines[version] = pipeline.build(version, retry)
            elapsed = round((time.perf_counter() - start) * 1000)
            logger.info("app: version %s loaded in %d ms", version, elapsed)
        return cls(pipelines)

    def __call__(
        self,
        question: str,
        asker_region: str | None = None,
        version: str = DEFAULT_VERSION,
    ) -> Iterator[dict[str, Any]]:
        check_answer_inputs(question, asker_region, version)
        if version not in self.pipelines:
            raise AnswerInputError(
                f"app: version {version!r} is not loaded "
                f"(config/app.yaml app_versions: {', '.join(self.pipelines)})"
            )
        return pipeline.stream_built(self.pipelines[version], question, asker_region)


def _lines(events: Iterator[dict[str, Any]]) -> Iterator[str]:
    """One JSON line for each event; the result is checked with `check_result`.
    The HTTP status is already 200, so an error after the first event is the last
    line, `{"type": "error", "detail": ...}`, and its traceback goes to the log."""
    try:
        for event in events:
            if event["type"] == "result":
                checked = check_result(event["result"])
                event = {"type": "result", "result": checked.model_dump()}
            yield json.dumps(event, ensure_ascii=False) + "\n"
    except Exception as error:
        logger.exception("app: the answer stream stopped")
        line = {"type": "error", "detail": _detail(error)}
        yield json.dumps(line, ensure_ascii=False) + "\n"


def _detail(error: Exception) -> str:
    """The text of an error for the page: `<module>: <cause>`, or for an SDK
    error `<sdk>: <error class>: <cause>` (D-new-app-05)."""
    if isinstance(error, PROVIDER_ERRORS):
        kind = type(error)
        return f"{kind.__module__.split('.')[0]}: {kind.__name__}: {error}"
    if isinstance(error, (*PIPELINE_ERRORS, AnswerInputError)):
        return str(error)
    return f"app: {type(error).__name__}: {error}"


def _input_error(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=422)


def _pipeline_error(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=502)


def _provider_error(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": _detail(error)}, status_code=502)
