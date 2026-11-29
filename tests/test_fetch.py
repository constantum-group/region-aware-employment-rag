import hashlib
import json
import logging
import threading
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml

from ragdemo.ingest import fetch
from ragdemo.ingest.fetch import (
    ConnectionProblem,
    FetchError,
    Response,
    load_config,
    main,
    read_topics,
    run,
    urllib_get,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

# The parameter table of ARCHITECTURE.md §5.1.
INGEST = {
    "fetch_delay_seconds": 10,
    "fetch_max_attempts": 3,
    "fetch_retry_wait_seconds": 60,
    "fetch_timeout_seconds": 30,
    "user_agent": "region-aware-employment-rag/0.1 (public research demo)",
}
NOW = datetime(2026, 11, 29, 15, 0, 0, tzinfo=UTC)

GB_URL = "https://www.gov.uk/paternity-pay-leave"
GB_API = "https://www.gov.uk/api/content/paternity-pay-leave"
NI_URL = "https://www.nidirect.gov.uk/articles/paternity-leave"
CAL_URL = "https://www.gov.uk/bank-holidays"
CAL_API = "https://www.gov.uk/api/content/bank-holidays"
CAL_JSON = "https://www.gov.uk/bank-holidays.json"

# Small hand-made samples (D-new-fetcher-07): only the fields that the fetcher checks.
GUIDE = json.dumps(
    {"schema_name": "guide", "details": {"parts": [{"title": "Overview"}]}}
).encode()
ANSWER = json.dumps(
    {"schema_name": "answer", "details": {"body": "<p>Rates</p>"}}
).encode()
CALENDAR_PAGE = json.dumps({"schema_name": "calendar", "details": {}}).encode()
CALENDAR = json.dumps(
    {"england-and-wales": {"division": "england-and-wales", "events": []}}
).encode()
HTML = b"<html><body><main><h1>Paternity leave</h1></main></body></html>"


def ok_json(body):
    return Response(200, {"content-type": "application/json; charset=utf-8"}, body)


def ok_html(body=HTML):
    return Response(200, {"content-type": "text/html; charset=utf-8"}, body)


def status(code, headers=None):
    return Response(code, headers or {}, b"")


class FakeHttp:
    """Gives the next answer for each URL and records each request. No network."""

    def __init__(self, answers):
        self.answers = {url: list(items) for url, items in answers.items()}
        self.calls = []

    def __call__(self, url, user_agent, timeout):
        self.calls.append((url, user_agent, timeout))
        answer = self.answers[url].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    @property
    def urls(self):
        return [call[0] for call in self.calls]


class FakeTime:
    """A clock that only moves when the fetcher sleeps."""

    def __init__(self):
        self.now = 0.0
        self.sleeps = []
        self.starts = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture
def project(tmp_path):
    """A temporary topics.csv, config and raw folder."""

    def make(gb_urls=GB_URL, ni_urls=NI_URL, rows=None, config=None):
        topics = tmp_path / "topics.csv"
        lines = ["topic,gb_urls,ni_urls,difference"]
        for row in rows or [("paternity leave", gb_urls, ni_urls)]:
            lines.append(",".join(row) + ",same")
        topics.write_text("\n".join(lines) + "\n", encoding="utf-8")
        config_path = tmp_path / "ingest.yaml"
        config_path.write_text(yaml.safe_dump(config or INGEST), encoding="utf-8")
        return {
            "topics_path": topics,
            "config_path": config_path,
            "raw_dir": tmp_path / "raw",
        }

    return make


def go(paths, http, fake_time=None):
    fake_time = fake_time or FakeTime()
    return run(
        **paths,
        http=http,
        sleep=fake_time.sleep,
        clock=fake_time.clock,
        now=lambda: NOW,
    )


def meta(paths, region, slug):
    path = paths["raw_dir"] / region / f"{slug}.meta.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_config_file_matches_parameter_table():
    """T-fetch-01: config/ingest.yaml loads and equals ARCHITECTURE.md §5.1."""
    assert load_config(REPO_ROOT / "config" / "ingest.yaml").model_dump() == INGEST


@pytest.mark.parametrize(
    ("values", "name"),
    [
        ({k: v for k, v in INGEST.items() if k != "fetch_max_attempts"}, "fetch_max"),
        ({**INGEST, "retries": 5}, "retries"),
        ({**INGEST, "fetch_timeout_seconds": "30"}, "fetch_timeout_seconds"),
        ({**INGEST, "fetch_max_attempts": 0}, "fetch_max_attempts"),
        ({**INGEST, "user_agent": ""}, "user_agent"),
    ],
)
def test_wrong_config_fails(tmp_path, values, name):
    """T-fetch-02: a missing, unknown or wrong config value stops with its name."""
    path = tmp_path / "ingest.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    with pytest.raises(FetchError, match=rf"fetch: ingest\.yaml: .*{name}"):
        load_config(path)


@pytest.mark.parametrize(
    ("gb", "ni", "cause"),
    [
        ("https://example.com/paternity-pay-leave", NI_URL, "must start with"),
        (GB_URL, "https://www.nidirect.gov.uk/information/x", "must start with"),
        (GB_URL + "?a=1", NI_URL, "no query"),
        ("https://www.gov.uk/Paternity_Pay", NI_URL, "not lowercase"),
        (GB_URL + ";https://www.gov.uk/guidance/paternity-pay-leave", NI_URL, "slug"),
    ],
)
def test_url_rules(project, gb, ni, cause):
    """T-fetch-03: a URL against the URL rules, or a slug used two times, stops."""
    paths = project(gb_urls=gb, ni_urls=ni)
    http = FakeHttp({})
    with pytest.raises(FetchError, match=cause):
        go(paths, http)
    assert http.calls == []


def test_url_in_two_topics_is_fetched_one_time(project):
    """T-fetch-04: a URL that is in more than one topic is fetched one time."""
    paths = project(rows=[("a", GB_URL, NI_URL), ("b", GB_URL, NI_URL)])
    http = FakeHttp({GB_API: [ok_json(GUIDE)], NI_URL: [ok_html()]})
    assert go(paths, http) == {"saved": 2, "skipped": 0, "retries": 0}
    assert http.urls == [GB_API, NI_URL]


@pytest.mark.parametrize("problem", ["missing", "no-ni-column"])
def test_wrong_topics_file_fails(project, problem):
    """T-fetch-23: a missing topics file or column stops with the file name."""
    paths = project()
    if problem == "missing":
        paths["topics_path"].unlink()
        cause = "file not found"
    else:
        paths["topics_path"].write_text("topic,gb_urls\na," + GB_URL + "\n")
        cause = "column not found: ni_urls"
    with pytest.raises(FetchError, match=rf"fetch: topics\.csv: {cause}"):
        go(paths, FakeHttp({}))


def test_real_topics_pass_the_url_rules():
    """T-fetch-05: each URL of data/topics.csv passes the URL rules (no network)."""
    pages = read_topics(REPO_ROOT / "data" / "topics.csv")
    assert {page.region for page in pages} == {"GB", "NI"}
    assert len(pages) == len({page.url for page in pages})


@pytest.mark.parametrize("sample", [GUIDE, ANSWER], ids=["parts", "body"])
def test_gb_page_is_saved_from_content_api(project, sample):
    """T-fetch-06: a GB page comes from the Content API, with the bytes and meta."""
    paths = project(ni_urls=NI_URL)
    http = FakeHttp({GB_API: [ok_json(sample)], NI_URL: [ok_html()]})
    go(paths, http)

    assert http.calls[0] == (GB_API, INGEST["user_agent"], 30)
    saved = paths["raw_dir"] / "GB" / "paternity-pay-leave.json"
    assert saved.read_bytes() == sample
    assert meta(paths, "GB", "paternity-pay-leave") == {
        "url": GB_URL,
        "region": "GB",
        "slug": "paternity-pay-leave",
        "fetched_at": "2026-11-29T15:00:00Z",
        "attempts": 1,
        "files": [
            {
                "name": "paternity-pay-leave.json",
                "source_url": GB_API,
                "content_type": "application/json",
                "bytes": len(sample),
                "sha256": hashlib.sha256(sample).hexdigest(),
            }
        ],
    }


def test_ni_page_is_saved_as_html(project):
    """T-fetch-07: an NI page is the HTML at its URL, saved with no change."""
    paths = project()
    http = FakeHttp({GB_API: [ok_json(GUIDE)], NI_URL: [ok_html()]})
    go(paths, http)

    assert (paths["raw_dir"] / "NI" / "paternity-leave.html").read_bytes() == HTML
    files = meta(paths, "NI", "paternity-leave")["files"]
    assert [(f["name"], f["source_url"]) for f in files] == [
        ("paternity-leave.html", NI_URL)
    ]
    assert not list(paths["raw_dir"].rglob("*.tmp"))


def test_old_temporary_file_is_written_over(project):
    """T-fetch-24: an old .tmp file from a stopped run is written over."""
    paths = project()
    folder = paths["raw_dir"] / "NI"
    folder.mkdir(parents=True)
    (folder / "paternity-leave.html.tmp").write_bytes(b"part of an old response")
    go(paths, FakeHttp({GB_API: [ok_json(GUIDE)], NI_URL: [ok_html()]}))
    assert (folder / "paternity-leave.html").read_bytes() == HTML
    assert not list(paths["raw_dir"].rglob("*.tmp"))


def test_calendar_page_also_gets_its_json_file(project, caplog):
    """T-fetch-08: a calendar page also gets <url>.json (D-new-fetcher-02)."""
    caplog.set_level(logging.INFO, logger=fetch.__name__)
    paths = project(gb_urls=CAL_URL)
    http = FakeHttp(
        {CAL_API: [ok_json(CALENDAR_PAGE)], CAL_JSON: [ok_json(CALENDAR)]}
        | {NI_URL: [ok_html()]}
    )
    go(paths, http)
    assert "saved GB/bank-holidays (requests=2 retries=0)" in caplog.text

    folder = paths["raw_dir"] / "GB"
    assert (folder / "bank-holidays.calendar.json").read_bytes() == CALENDAR
    names = [f["name"] for f in meta(paths, "GB", "bank-holidays")["files"]]
    assert names == ["bank-holidays.json", "bank-holidays.calendar.json"]


def test_second_run_skips_saved_pages(project, caplog):
    """T-fetch-09: a second run sends no request and reports the pages as skipped."""
    paths = project()
    go(paths, FakeHttp({GB_API: [ok_json(GUIDE)], NI_URL: [ok_html()]}))

    caplog.set_level(logging.INFO, logger=fetch.__name__)
    second = FakeHttp({})
    assert go(paths, second) == {"saved": 0, "skipped": 2, "retries": 0}
    assert second.calls == []
    assert "skipped GB/paternity-pay-leave" in caplog.text


@pytest.mark.parametrize(
    "change", ["delete", "edit", "other-url", "bad-json", "no-files", "no-sha256"]
)
def test_changed_saved_page_fails(project, change):
    """T-fetch-10: a saved page that is missing, changed or unreadable stops the run."""
    paths = project()
    go(paths, FakeHttp({GB_API: [ok_json(GUIDE)], NI_URL: [ok_html()]}))
    folder = paths["raw_dir"] / "NI"
    if change == "delete":
        (folder / "paternity-leave.html").unlink()
    elif change == "edit":
        (folder / "paternity-leave.html").write_bytes(b"<html>edited</html>")
    elif change == "bad-json":
        (folder / "paternity-leave.meta.json").write_text("{not json")
    else:
        data = meta(paths, "NI", "paternity-leave")
        if change == "other-url":
            data["url"] = NI_URL + "-old"
        elif change == "no-files":
            del data["files"]
        else:
            del data["files"][0]["sha256"]
        (folder / "paternity-leave.meta.json").write_text(json.dumps(data))

    with pytest.raises(FetchError, match=r"delete paternity-leave\.\*"):
        go(paths, FakeHttp({}))


@pytest.mark.parametrize(
    ("gb_answer", "cause"),
    [
        (status(404), "HTTP 404"),
        (status(403), "HTTP 403"),
        (
            status(301, {"location": "https://www.gov.uk/new"}),
            "redirect .*https://www.gov.uk/new.*topics.csv",
        ),
        (ok_html(), "content type 'text/html'"),
        (ok_json(b"{not json"), "not valid JSON"),
        (ok_json(b"[]"), "not a JSON object"),
        (ok_json(b'{"schema_name": "answer", "details": {}}'), "no details.body"),
    ],
)
def test_content_check_failures(project, gb_answer, cause):
    """T-fetch-11: a failed status or content check stops the run, with no retry."""
    paths = project()
    http = FakeHttp({GB_API: [gb_answer]})
    with pytest.raises(FetchError, match=cause):
        go(paths, http)
    assert http.urls == [GB_API]
    assert not (paths["raw_dir"] / "GB").exists()


@pytest.mark.parametrize(
    ("ni_answer", "cause"),
    [
        (ok_html(b"  \n"), "body is empty"),
        (ok_json(b"{}"), "content type 'application/json'"),
    ],
)
def test_html_check_failures(project, ni_answer, cause):
    """T-fetch-12: an NI response that is empty or not HTML stops the run."""
    paths = project()
    http = FakeHttp({GB_API: [ok_json(GUIDE)], NI_URL: [ni_answer]})
    with pytest.raises(FetchError, match=cause):
        go(paths, http)


@pytest.mark.parametrize(
    ("calendar", "cause"),
    [
        (ok_json(b'{"x": {}}'), "calendar entry 'x'"),
        (ok_html(), "content type 'text/html'"),
    ],
)
def test_failed_calendar_file_leaves_no_file(project, calendar, cause):
    """T-fetch-13: a bad calendar file stops the run and saves no file of the page."""
    paths = project(gb_urls=CAL_URL)
    http = FakeHttp({CAL_API: [ok_json(CALENDAR_PAGE)], CAL_JSON: [calendar]})
    with pytest.raises(FetchError, match=cause):
        go(paths, http)
    assert not (paths["raw_dir"] / "GB").exists()


@pytest.mark.parametrize(
    ("first", "cause"),
    [
        (ConnectionProblem("no response (timed out)"), "timed out"),
        (status(503), "HTTP 503"),
        (status(429), "HTTP 429"),
        (status(429, {"retry-after": "60"}), "HTTP 429"),
    ],
)
def test_retry_after_a_temporary_problem(project, caplog, first, cause):
    """T-fetch-14: a temporary problem gets a retry, a WARNING and the retry wait."""
    paths = project()
    http = FakeHttp({GB_API: [first, ok_json(GUIDE)], NI_URL: [ok_html()]})
    fake_time = FakeTime()
    caplog.set_level(logging.INFO, logger=fetch.__name__)

    assert go(paths, http, fake_time) == {"saved": 2, "skipped": 0, "retries": 1}
    assert 60 in fake_time.sleeps
    assert meta(paths, "GB", "paternity-pay-leave")["attempts"] == 2
    assert "saved GB/paternity-pay-leave (requests=1 retries=1)" in caplog.text
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    message = warnings[0].getMessage()
    assert message.startswith(f"fetch: {GB_API}: ")
    assert cause in message


@pytest.mark.parametrize(
    "answer", [status(503), status(429), ConnectionProblem("no response")]
)
def test_last_try_fails(project, answer):
    """T-fetch-15: after fetch_max_attempts failed tries, the run stops."""
    paths = project()
    http = FakeHttp({GB_API: [answer, answer, answer]})
    with pytest.raises(FetchError, match=r"after 3 tries"):
        go(paths, http)
    assert http.urls == [GB_API] * 3


@pytest.mark.parametrize(
    ("retry_after", "cause"), [("120", "longer than"), ("Wed, 1 Dec", "not a number")]
)
def test_retry_after_too_long_fails(project, retry_after, cause):
    """T-fetch-16: a 429 with a long or unreadable Retry-After stops, no retry."""
    paths = project()
    http = FakeHttp({GB_API: [status(429, {"retry-after": retry_after})]})
    with pytest.raises(FetchError, match=cause):
        go(paths, http)
    assert http.urls == [GB_API]


def test_delay_between_requests(project):
    """T-fetch-17: there are fetch_delay_seconds between the starts of 2 requests."""
    paths = project()
    starts = []
    inner = FakeHttp({GB_API: [ok_json(GUIDE)], NI_URL: [ok_html()]})
    fake_time = FakeTime()

    def http(url, user_agent, timeout):
        starts.append(fake_time.now)
        return inner(url, user_agent, timeout)

    go(paths, http, fake_time)
    assert starts[1] - starts[0] >= 10


def test_log_gives_parameters_and_summary(project, caplog):
    """T-fetch-18: the log gives each parameter as name=value, and a summary."""
    caplog.set_level(logging.INFO, logger=fetch.__name__)
    paths = project()
    go(paths, FakeHttp({GB_API: [ok_json(GUIDE)], NI_URL: [ok_html()]}))
    for name, value in INGEST.items():
        assert f"fetch: {name}={value}" in caplog.text
    assert "fetch: done: 2 saved, 0 skipped, 0 retries" in caplog.text


def test_argument_gives_usage(capsys):
    """T-fetch-19: an argument prints the usage on stderr and exits with code 2."""
    http = FakeHttp({})
    assert main(["--all"], http=http) == 2
    assert capsys.readouterr().err.strip() == fetch.USAGE
    assert http.calls == []


def test_error_exits_with_code_1(project, caplog):
    """T-fetch-20: a FetchError is logged with its cause and the exit code is 1."""
    paths = project()
    http = FakeHttp({GB_API: [status(404)]})
    fake_time = FakeTime()
    code = main([], **paths, http=http, sleep=fake_time.sleep, clock=fake_time.clock)
    assert code == 1
    assert f"fetch: {GB_API}: HTTP 404" in caplog.text


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/page":
            self.server.user_agents.append(self.headers["User-Agent"])
            body = b"<html>ok</html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/short":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", "100")
            self.end_headers()
            self.wfile.write(b"<html>")
            self.close_connection = True
        elif self.path == "/moved":
            self.send_response(301)
            self.send_header("Location", "/page")
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self.send_response(503)
            self.send_header("Content-Length", "0")
            self.end_headers()

    def log_message(self, *args):
        pass


@pytest.fixture
def local_server():
    """An HTTP server on 127.0.0.1 in this process. No network outside the laptop."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    server.user_agents = []
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()


def test_urllib_get_returns_each_status(local_server):
    """T-fetch-21: urllib_get sends the User-Agent, returns each status, no redirect."""
    base = f"http://127.0.0.1:{local_server.server_port}"

    page = urllib_get(base + "/page", "test-agent", 5)
    assert (page.status, page.media_type, page.body) == (
        200,
        "text/html",
        b"<html>ok</html>",
    )
    assert local_server.user_agents == ["test-agent"]

    moved = urllib_get(base + "/moved", "test-agent", 5)
    assert (moved.status, moved.headers["location"]) == (301, "/page")
    assert local_server.user_agents == ["test-agent"]

    assert urllib_get(base + "/down", "test-agent", 5).status == 503


def test_urllib_get_connection_problem(local_server):
    """T-fetch-22: a refused connection or a cut response is a ConnectionProblem."""
    cut = f"http://127.0.0.1:{local_server.server_port}/short"
    with pytest.raises(ConnectionProblem, match="no response"):
        urllib_get(cut, "test-agent", 5)

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_port
    server.server_close()
    with pytest.raises(ConnectionProblem, match="no response"):
        urllib_get(f"http://127.0.0.1:{port}/page", "test-agent", 5)
