"""Fetch the GOV.UK and nidirect pages of `data/topics.csv` into `data/raw/`.

Usage: uv run --locked python -m ragdemo.ingest.fetch

The contract is in ARCHITECTURE.md §2.3. GB pages come from the GOV.UK Content API,
NI pages are HTML. Each page gets its response files and a `<slug>.meta.json` file,
written last. A page with a `.meta.json` file is skipped. The first error stops the
run with a `FetchError` that names the URL (or file) and the cause.
"""

from __future__ import annotations

import csv
import hashlib
import http.client
import json
import logging
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[3]
TOPICS_CSV = REPO_ROOT / "data" / "topics.csv"
CONFIG_FILE = REPO_ROOT / "config" / "ingest.yaml"
RAW_DIR = REPO_ROOT / "data" / "raw"
USAGE = "usage: uv run --locked python -m ragdemo.ingest.fetch"
USAGE_EXIT_CODE = 2
ERROR_EXIT_CODE = 1

CONTENT_API = "https://www.gov.uk/api/content/"
PREFIXES = {
    "GB": "https://www.gov.uk/",
    "NI": "https://www.nidirect.gov.uk/articles/",
}
COLUMNS = {"GB": "gb_urls", "NI": "ni_urls"}
Region = Literal["GB", "NI"]
SLUG_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


class FetchError(Exception):
    """A URL, a response, a saved file or the config is wrong. The run stops."""


class ConnectionProblem(Exception):
    """A request got no HTTP response: a connection error or a timeout."""


class FetchConfig(BaseModel):
    """The fetcher parameters (ARCHITECTURE.md §5.1)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    fetch_delay_seconds: int = Field(ge=0)
    fetch_max_attempts: int = Field(ge=1)
    fetch_retry_wait_seconds: int = Field(ge=0)
    fetch_timeout_seconds: int = Field(gt=0)
    user_agent: str = Field(min_length=1)


@dataclass(frozen=True)
class Response:
    """One HTTP response. `headers` has lowercase names."""

    status: int
    headers: dict[str, str]
    body: bytes

    @property
    def media_type(self) -> str:
        return self.headers.get("content-type", "").split(";")[0].strip().lower()


@dataclass(frozen=True)
class Page:
    region: Region
    url: str
    slug: str


Http = Callable[[str, str, int], Response]


@dataclass
class Pacer:
    """Keeps `delay` seconds between the start of two requests."""

    delay: int
    clock: Callable[[], float]
    sleep: Callable[[float], None]
    last_start: float | None = field(default=None)

    def wait(self) -> None:
        if self.last_start is not None:
            remaining = self.last_start + self.delay - self.clock()
            if remaining > 0:
                self.sleep(remaining)
        self.last_start = self.clock()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _lower(headers: Any) -> dict[str, str]:
    return {name.lower(): value for name, value in headers.items()}


def urllib_get(url: str, user_agent: str, timeout: int) -> Response:
    """Send one GET request. Do not follow a redirect. Return each HTTP status."""
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with opener.open(request, timeout=timeout) as reply:
            return Response(reply.status, _lower(reply.headers), reply.read())
    except urllib.error.HTTPError as error:
        return Response(error.code, _lower(error.headers), error.read())
    except (
        urllib.error.URLError,
        TimeoutError,
        ConnectionError,
        http.client.HTTPException,
    ) as error:
        raise ConnectionProblem(f"no response ({error})") from error


def load_config(path: Path = CONFIG_FILE) -> FetchConfig:
    """Read and check `config/ingest.yaml`."""
    if not path.is_file():
        raise FetchError(f"fetch: {path.name}: file not found ({path})")
    try:
        raw: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise FetchError(f"fetch: {path.name}: not valid YAML: {error}") from error
    if not isinstance(raw, dict):
        raise FetchError(f"fetch: {path.name}: must hold a mapping of names to values")
    try:
        return FetchConfig.model_validate(raw)
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in item['loc']) or 'config'}: {item['msg']}"
            for item in error.errors()
        )
        raise FetchError(f"fetch: {path.name}: {problems}") from error


def read_topics(path: Path = TOPICS_CSV) -> list[Page]:
    """The pages of `topics.csv`, in file order, each URL one time."""
    if not path.is_file():
        raise FetchError(f"fetch: {path.name}: file not found ({path})")
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        missing = [c for c in COLUMNS.values() if c not in (reader.fieldnames or [])]
    if missing:
        raise FetchError(f"fetch: {path.name}: column not found: {', '.join(missing)}")
    pages: list[Page] = []
    seen_urls: set[str] = set()
    slugs: dict[tuple[str, str], str] = {}
    for row in rows:
        for region, column in COLUMNS.items():
            for url in row[column].split(";"):
                if url in seen_urls:
                    continue
                page = _page(region, url)
                other = slugs.get((region, page.slug))
                if other is not None:
                    raise FetchError(
                        f"fetch: {url}: slug '{page.slug}' is also the slug of {other}"
                    )
                slugs[(region, page.slug)] = url
                seen_urls.add(url)
                pages.append(page)
    return pages


def _page(region: Region, url: str) -> Page:
    prefix = PREFIXES[region]
    if not url.startswith(prefix):
        raise FetchError(f"fetch: {url}: a {region} URL must start with {prefix}")
    parts = urlsplit(url)
    if parts.query or parts.fragment:
        raise FetchError(f"fetch: {url}: the URL must have no query and no fragment")
    slug = parts.path.rstrip("/").split("/")[-1]
    if not SLUG_PATTERN.fullmatch(slug):
        raise FetchError(f"fetch: {url}: slug '{slug}' is not lowercase words and '-'")
    return Page(region, url, slug)


def get_with_retries(
    url: str, http: Http, config: FetchConfig, pacer: Pacer
) -> tuple[Response, int]:
    """One request with the retries of the RULES.md §7 exception. Return the tries."""
    tries = config.fetch_max_attempts
    for attempt in range(1, tries + 1):
        pacer.wait()
        try:
            response = http(url, config.user_agent, config.fetch_timeout_seconds)
        except ConnectionProblem as problem:
            cause = str(problem)
        else:
            if response.status == 429:
                _check_retry_after(url, response, config)
                cause = "HTTP 429"
            elif 500 <= response.status <= 599:
                cause = f"HTTP {response.status}"
            else:
                return response, attempt
        if attempt == tries:
            raise FetchError(f"fetch: {url}: {cause} (after {tries} tries)")
        logger.warning(
            "fetch: %s: %s; try %d of %d in %d s",
            url,
            cause,
            attempt + 1,
            tries,
            config.fetch_retry_wait_seconds,
        )
        pacer.sleep(config.fetch_retry_wait_seconds)
    raise AssertionError("unreachable")  # pragma: no cover


def _check_retry_after(url: str, response: Response, config: FetchConfig) -> None:
    value = response.headers.get("retry-after")
    if value is None:
        return
    if not value.strip().isdigit():
        raise FetchError(
            f"fetch: {url}: HTTP 429, Retry-After '{value}' is not a number of seconds"
        )
    if int(value) > config.fetch_retry_wait_seconds:
        raise FetchError(
            f"fetch: {url}: HTTP 429, Retry-After {value} s is longer than "
            f"fetch_retry_wait_seconds ({config.fetch_retry_wait_seconds} s)"
        )


def _check_status(url: str, response: Response) -> None:
    if response.status == 200:
        return
    if 300 <= response.status <= 399:
        location = response.headers.get("location", "(no Location header)")
        raise FetchError(
            f"fetch: {url}: redirect (HTTP {response.status}) to {location}; "
            "update data/topics.csv"
        )
    raise FetchError(f"fetch: {url}: HTTP {response.status}")


def _check_media_type(url: str, response: Response, expected: str) -> None:
    if response.media_type != expected:
        raise FetchError(
            f"fetch: {url}: content type '{response.media_type}', expected '{expected}'"
        )


def _read_json(url: str, response: Response) -> Any:
    try:
        return json.loads(response.body)
    except ValueError as error:
        raise FetchError(
            f"fetch: {url}: response is not valid JSON ({error})"
        ) from error


def check_content_api(url: str, response: Response) -> bool:
    """Check a Content API response. Return True for a calendar page."""
    _check_status(url, response)
    _check_media_type(url, response, "application/json")
    data = _read_json(url, response)
    if not isinstance(data, dict):
        raise FetchError(f"fetch: {url}: the response is not a JSON object")
    schema = data.get("schema_name")
    if schema == "calendar":
        return True
    details = data.get("details")
    if isinstance(details, dict) and ("body" in details or "parts" in details):
        return False
    raise FetchError(
        f"fetch: {url}: no details.body and no details.parts (schema_name={schema!r})"
    )


def check_calendar(url: str, response: Response) -> None:
    """Check a GOV.UK calendar file, for example `bank-holidays.json`."""
    _check_status(url, response)
    _check_media_type(url, response, "application/json")
    data = _read_json(url, response)
    if not isinstance(data, dict) or not data:
        raise FetchError(f"fetch: {url}: the calendar is not a non-empty JSON object")
    for key, value in data.items():
        if not (
            isinstance(value, dict)
            and isinstance(value.get("division"), str)
            and isinstance(value.get("events"), list)
        ):
            raise FetchError(
                f"fetch: {url}: calendar entry '{key}' has no 'division' or no 'events'"
            )


def check_html(url: str, response: Response) -> None:
    """Check an nidirect HTML response."""
    _check_status(url, response)
    _check_media_type(url, response, "text/html")
    if not response.body.strip():
        raise FetchError(f"fetch: {url}: the response body is empty")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def _refetch_hint(page: Page) -> str:
    return f"delete {page.slug}.* in data/raw/{page.region}/ to fetch it again"


def is_saved(page: Page, folder: Path) -> bool:
    """True when the page has a `.meta.json` file and its files are unchanged."""
    meta_path = folder / f"{page.slug}.meta.json"
    if not meta_path.is_file():
        return False
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise FetchError(
            f"fetch: {page.url}: {meta_path.name} is not valid JSON ({error}); "
            + _refetch_hint(page)
        ) from error
    files = meta.get("files") if isinstance(meta, dict) else None
    if not isinstance(files, list) or not all(
        isinstance(entry, dict) and {"name", "sha256"} <= entry.keys()
        for entry in files
    ):
        raise FetchError(
            f"fetch: {page.url}: {meta_path.name} has no list of files with "
            "'name' and 'sha256'; " + _refetch_hint(page)
        )
    if meta.get("url") != page.url:
        raise FetchError(
            f"fetch: {page.url}: {meta_path.name} is for {meta.get('url')}; "
            + _refetch_hint(page)
        )
    for entry in files:
        path = folder / entry["name"]
        if not path.is_file() or _sha256(path.read_bytes()) != entry["sha256"]:
            raise FetchError(
                f"fetch: {page.url}: saved file {entry['name']} is missing or changed; "
                + _refetch_hint(page)
            )
    return True


def fetch_page(
    page: Page,
    folder: Path,
    http: Http,
    config: FetchConfig,
    pacer: Pacer,
    now: Callable[[], datetime],
) -> tuple[int, int]:
    """Fetch, check and save one page. Return the number of requests and of retries.

    All responses of the page are fetched and checked before the first file is
    written, so a failed request leaves no file of the page.
    """
    files: list[tuple[str, str, Response]] = []
    tries: list[int] = []
    if page.region == "GB":
        api_url = CONTENT_API + urlsplit(page.url).path.lstrip("/")
        response, attempts = get_with_retries(api_url, http, config, pacer)
        tries.append(attempts)
        is_calendar = check_content_api(api_url, response)
        files.append((f"{page.slug}.json", api_url, response))
        if is_calendar:
            calendar_url = page.url.rstrip("/") + ".json"
            calendar, attempts = get_with_retries(calendar_url, http, config, pacer)
            tries.append(attempts)
            check_calendar(calendar_url, calendar)
            files.append((f"{page.slug}.calendar.json", calendar_url, calendar))
    else:
        response, attempts = get_with_retries(page.url, http, config, pacer)
        tries.append(attempts)
        check_html(page.url, response)
        files.append((f"{page.slug}.html", page.url, response))

    folder.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, source_url, saved in files:
        _write_atomic(folder / name, saved.body)
        entries.append(
            {
                "name": name,
                "source_url": source_url,
                "content_type": saved.media_type,
                "bytes": len(saved.body),
                "sha256": _sha256(saved.body),
            }
        )
    meta = {
        "url": page.url,
        "region": page.region,
        "slug": page.slug,
        "fetched_at": now().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "attempts": sum(tries),
        "files": entries,
    }
    text = json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
    _write_atomic(folder / f"{page.slug}.meta.json", text.encode("utf-8"))
    return len(tries), sum(attempt - 1 for attempt in tries)


def run(
    *,
    topics_path: Path = TOPICS_CSV,
    config_path: Path = CONFIG_FILE,
    raw_dir: Path = RAW_DIR,
    http: Http = urllib_get,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> dict[str, int]:
    """Fetch each page of `topics.csv`. Return the numbers saved, skipped, retries."""
    config = load_config(config_path)
    for name, value in config.model_dump().items():
        logger.info("fetch: %s=%s", name, value)
    pages = read_topics(topics_path)
    pacer = Pacer(config.fetch_delay_seconds, clock, sleep)
    summary = {"saved": 0, "skipped": 0, "retries": 0}
    for page in pages:
        folder = raw_dir / page.region
        if is_saved(page, folder):
            summary["skipped"] += 1
            logger.info("fetch: skipped %s/%s (saved before)", page.region, page.slug)
            continue
        requests, retries = fetch_page(page, folder, http, config, pacer, now)
        summary["saved"] += 1
        summary["retries"] += retries
        logger.info(
            "fetch: saved %s/%s (requests=%d retries=%d)",
            page.region,
            page.slug,
            requests,
            retries,
        )
    logger.info(
        "fetch: done: %d saved, %d skipped, %d retries",
        summary["saved"],
        summary["skipped"],
        summary["retries"],
    )
    return summary


def main(arguments: list[str], **run_options: Any) -> int:
    if arguments:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT_CODE
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run(**run_options)
    except FetchError as error:
        logger.error("%s", error)
        return ERROR_EXIT_CODE
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
