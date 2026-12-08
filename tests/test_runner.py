"""Tests of the eval runner (card RAG 5.1, ARCHITECTURE.md §2.12, D-new-eval-02).

The tests use the fake pipeline (no model, no API call). The test-set guard tests
use a real git repository in a temporary folder.
"""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime

import pytest
from fake_pipeline import FakePipeline

from ragdemo.contract import check_result
from ragdemo.eval import runner
from ragdemo.eval.questions import PLAN_COUNTS, Question
from ragdemo.eval.runner import RunnerError, changed_files, main, run
from ragdemo.files import REPO_ROOT, sha256

TEST_SET = b'{"id": "t-single-01"}\n'
TEST_V2_SET = b'{"id": "v-single-01"}\n'
REGIONS = ("GB", "NI", None)


def questions_of(set_name):
    prefix = "d" if set_name == "dev" else "t"
    return [
        Question(
            id=f"{prefix}-single-0{number}",
            set=set_name,
            kind="single",
            asker_region=region,
            question=f"Question {number}?",
            gold_answer="Answer.",
            gold_sources=("https://www.gov.uk/x#a",),
            answerable=True,
            notes="",
        )
        for number, region in enumerate(REGIONS, start=1)
    ]


def loader(set_name, root):
    return questions_of(set_name)


def fake_git(arguments, root):
    """A git with a clean working tree at commit c0ffee."""
    if arguments[0] == "status":
        return b""
    assert arguments == ["rev-parse", "HEAD"]
    return b"c0ffee\n"


class Clock:
    """A clock that gives a new second at each call."""

    def __init__(self):
        self.second = 0

    def __call__(self):
        self.second += 1
        return datetime(2026, 12, 2, 18, 0, self.second, tzinfo=UTC)


def make_root(tmp_path):
    root = tmp_path / "repo"
    for folder in ("config", "questions", "eval"):
        (root / folder).mkdir(parents=True)
    for version in ("baseline", "fixed", "fix1"):
        (root / "config" / f"{version}.yaml").write_bytes(b"top_k: 4\n")
    (root / "questions" / "dev.jsonl").write_bytes(b'{"id": "d-single-01"}\n')
    (root / "questions" / "test.jsonl").write_bytes(TEST_SET)
    (root / "eval" / "frozen.sha256").write_text(
        f"{sha256(TEST_SET)}  questions/test.jsonl\n", encoding="utf-8"
    )
    return root


def git(root, *arguments):
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "tag.gpgsign=false",
            *arguments,
        ],
        cwd=root,
        check=True,
        capture_output=True,
    )


def make_repo(tmp_path, tag=True):
    """A git repository with the frozen test set committed and tagged."""
    root = make_root(tmp_path)
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "freeze")
    if tag:
        git(root, "tag", runner.TEST_SETS["test"].frozen_tag)
    return root


def make_v2_repo(tmp_path):
    """A git repository with the frozen test-v2 set and the tags of test-v2: the
    freeze tag and the config tag of each version."""
    root = make_root(tmp_path)
    (root / "config" / "fixed-v2.yaml").write_bytes(b"top_k: 8\n")
    (root / "questions" / "test-v2.jsonl").write_bytes(TEST_V2_SET)
    (root / "eval" / "frozen-test-v2.sha256").write_text(
        f"{sha256(TEST_V2_SET)}  questions/test-v2.jsonl\n", encoding="utf-8"
    )
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "freeze")
    test_v2 = runner.TEST_SETS["test-v2"]
    for tag in (test_v2.frozen_tag, *test_v2.versions.values()):
        git(root, "tag", tag)
    return root


def run_fake(root, set_name="dev", *, stream=None, git_function=fake_git, **options):
    return run(
        options.pop("version", "baseline"),
        set_name,
        root=root,
        stream=stream or FakePipeline(root / "config").stream,
        git=git_function,
        questions=loader,
        now=Clock(),
        **options,
    )


def run_test(root, **options):
    return run(
        options.pop("version", "baseline"),
        "test",
        root=root,
        stream=options.pop("stream", FakePipeline(root / "config").stream),
        questions=loader,
        now=Clock(),
        **options,
    )


def read_lines(root, set_name="dev"):
    path = root / "results" / "baseline" / set_name / "outputs.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def read_record(root, set_name="dev"):
    path = root / "results" / "baseline" / set_name / "run.json"
    return json.loads(path.read_text(encoding="utf-8"))


def no_call(question, asker_region=None, version="fixed"):
    raise AssertionError("answer_stream() must not be called")


def stop_on_second(root):
    fake = FakePipeline(root / "config")

    def stream(question, asker_region=None, version="fixed"):
        if question == "Question 2?":
            raise RuntimeError("API down")
        return fake.stream(question, asker_region, version)

    return stream


def test_dev_run_writes_outputs_and_record(tmp_path):
    """T-runner-01: Card RAG 5.1: a dev run sends each question with its asker
    region and the version to answer_stream() (D-new-fixedv2-07 item C), writes
    one outputs.jsonl line for each question in file order (id, asker_region,
    question, raw result that passes the contract, first_text_ms), and writes
    run.json with the version, the set, the git commit, the
    changed files, the config hash, the question-file hash, the times and forced
    false."""
    root = make_root(tmp_path)
    fake = FakePipeline(root / "config")
    summary = run_fake(root, stream=fake.stream)
    assert summary == (3, 3, 0, 0, pytest.approx(0.00009))
    assert [call[1:] for call in fake.calls] == [(r, "baseline") for r in REGIONS]
    lines = read_lines(root)
    assert [line["id"] for line in lines] == [
        "d-single-01",
        "d-single-02",
        "d-single-03",
    ]
    assert [line["asker_region"] for line in lines] == list(REGIONS)
    assert lines[0]["question"] == "Question 1?"
    for line in lines:
        check_result(line["result"])
        assert isinstance(line["first_text_ms"], int) and line["first_text_ms"] >= 0
    record = read_record(root)
    assert (record["version"], record["set"]) == ("baseline", "dev")
    assert record["git_commit"] == "c0ffee" and record["changed_files"] == []
    assert record["config_sha256"] == sha256(b"top_k: 4\n")
    assert record["questions_sha256"] == sha256(b'{"id": "d-single-01"}\n')
    assert record["finished_at"] is not None and record["forced"] is False


def test_run_continues_where_it_stopped(tmp_path):
    """T-runner-02: Card RAG 5.1 "resumable (skips done ids)": an error in answer()
    stops the run with that error (not caught) and keeps the saved lines; the next
    run answers only the questions with no line; a run after a complete run
    answers none and does not change finished_at."""
    root = make_root(tmp_path)
    with pytest.raises(RuntimeError, match="API down"):
        run_fake(root, stream=stop_on_second(root))
    assert len(read_lines(root)) == 1
    assert read_record(root)["finished_at"] is None
    summary = run_fake(root)
    assert (summary.answered_now, summary.done_before) == (2, 1)
    assert [line["id"] for line in read_lines(root)] == [
        "d-single-01",
        "d-single-02",
        "d-single-03",
    ]
    finished = read_record(root)["finished_at"]
    assert run_fake(root).answered_now == 0
    assert read_record(root)["finished_at"] == finished


def test_contract_break_stops_the_run(tmp_path):
    """T-runner-03: answer() contract (ARCHITECTURE.md §2.2): a result that breaks
    the contract stops the run with RunnerError that names the question id and the
    contract problem; no line is written for it."""
    root = make_root(tmp_path)

    def bad(question, asker_region=None, version="fixed"):
        return iter([{"type": "text", "text": "x"}, {"type": "result", "result": {}}])

    with pytest.raises(RunnerError, match="runner: d-single-01: contract: "):
        run_fake(root, stream=bad)
    assert read_lines(root) == []


def test_tampered_test_set_is_refused(tmp_path):
    """T-runner-04: Card RAG 5.1 "Done when: tampered test file is rejected" and
    D-new-eval-02: a test run stops before any answer() call when test.jsonl does
    not agree with eval/frozen.sha256; when a changed test.jsonl and a new
    frozen.sha256 are committed (the file is not the file of the tag
    test-set-frozen); and when the tag does not exist."""
    root = make_repo(tmp_path / "a")
    (root / "questions" / "test.jsonl").write_bytes(TEST_SET + b"changed\n")
    with pytest.raises(RunnerError, match="changed after the freeze"):
        run_test(root, stream=no_call)

    root = make_repo(tmp_path / "b")
    changed = TEST_SET + b"changed\n"
    (root / "questions" / "test.jsonl").write_bytes(changed)
    (root / "eval" / "frozen.sha256").write_text(
        f"{sha256(changed)}  questions/test.jsonl\n", encoding="utf-8"
    )
    git(root, "commit", "-q", "-am", "change the test set")
    with pytest.raises(RunnerError, match="is not the file of the tag"):
        run_test(root, stream=no_call)

    root = make_repo(tmp_path / "c", tag=False)
    with pytest.raises(RunnerError, match="runner: git show test-set-frozen"):
        run_test(root, stream=no_call)
    assert not (root / "results").exists()


def test_test_run_needs_a_clean_tree(tmp_path):
    """T-runner-05: D-new-eval-02: a test run stops when the working tree has a
    changed file or a new file outside results/, or a file moved from outside
    results/ into results/ (both paths of a rename are checked), and names it; a
    path with a space or a non-ASCII character is not quoted; files in results/
    are permitted."""
    root = make_repo(tmp_path)
    (root / "config" / "baseline.yaml").write_text("top_k: 6\n", encoding="utf-8")
    with pytest.raises(RunnerError, match="clean working tree.*config/baseline.yaml"):
        run_test(root, stream=no_call)
    git(root, "checkout", "--", "config/baseline.yaml")

    (root / "new file.txt").write_text("x", encoding="utf-8")
    with pytest.raises(RunnerError, match="changed: new file.txt"):
        run_test(root, stream=no_call)
    (root / "new file.txt").unlink()

    (root / "results").mkdir()
    git(root, "mv", "config/fixed.yaml", "results/fixed copy.yaml")
    with pytest.raises(RunnerError, match="changed: config/fixed.yaml"):
        run_test(root, stream=no_call)
    git(root, "mv", "results/fixed copy.yaml", "config/fixed.yaml")

    (root / "results" / "note é.txt").write_text("x", encoding="utf-8")
    assert changed_files(root, runner.run_git) == []
    assert run_test(root).answered_now == 3


def test_second_test_run_is_refused_unless_forced(tmp_path, caplog):
    """T-runner-06: Card RAG 5.1 and R-08: an incomplete test run continues; a
    second test run of the same version after a complete run is refused; --force
    moves the old run.json and outputs.jsonl to superseded/<time>/, logs a
    WARNING, and writes a new record with forced true."""
    root = make_repo(tmp_path)
    with pytest.raises(RuntimeError, match="API down"):
        run_test(root, stream=stop_on_second(root))
    assert run_test(root).answered_now == 2
    with pytest.raises(RunnerError, match="a complete test run exists.*--force"):
        run_test(root, stream=no_call)
    caplog.set_level("INFO")
    assert run_test(root, force=True).answered_now == 3
    warnings = [r for r in caplog.records if r.levelname == "WARNING"]
    assert len(warnings) == 1 and "forced new run" in warnings[0].getMessage()
    superseded = list((root / "results" / "baseline" / "test" / "superseded").iterdir())
    assert len(superseded) == 1
    assert sorted(p.name for p in superseded[0].iterdir()) == [
        "outputs.jsonl",
        "run.json",
    ]
    assert read_record(root, "test")["forced"] is True
    assert len(read_lines(root, "test")) == 3


def test_only_baseline_and_fixed_run_on_the_test_set(tmp_path):
    """T-runner-07: R-08 and brief rule 2: only the versions baseline and fixed run
    on the test set; another version (fix1) is refused before any answer() call;
    on dev, fix1 runs."""
    root = make_repo(tmp_path)
    with pytest.raises(RunnerError, match="'fix1' cannot run on the test set"):
        run_test(root, version="fix1", stream=no_call)
    assert run_fake(root, version="fix1").answered_now == 3


def run_v2(root, version, **options):
    return run(
        version,
        "test-v2",
        root=root,
        stream=options.pop("stream", FakePipeline(root / "config").stream),
        questions=loader,
        now=Clock(),
        **options,
    )


def test_only_three_versions_run_on_test_v2(tmp_path):
    """T-runner-14: D-new-fixedv2-02 and R-18 (card RAG 12.6): only baseline, fixed
    and fixed-v2 run on test-v2; another version (fix1) is refused before any
    answer() call or git command, with the rule R-18."""
    root = make_v2_repo(tmp_path)

    def no_git(arguments, root):
        raise AssertionError(f"git was called: {arguments}")

    with pytest.raises(RunnerError, match="'fix1' cannot run on the test-v2 set.*R-18"):
        run_v2(root, "fix1", stream=no_call, git=no_git)
    for version in ("baseline", "fixed", "fixed-v2"):
        assert run_v2(root, version).answered_now == 3
        record = json.loads(
            (root / "results" / version / "test-v2" / "run.json").read_text("utf-8")
        )
        assert record["set"] == "test-v2" and record["finished_at"] is not None


def test_test_v2_guards(tmp_path):
    """T-runner-16: D-new-fixedv2-05 and D-new-testv2-01 (card RAG 12.6): a test-v2
    run stops before any answer() call when test-v2.jsonl does not agree with
    eval/frozen-test-v2.sha256; when a changed set and hash are committed (not the
    file of the tag test-v2-frozen); when the config of the version is not the file
    of its tag (fixed: fixed-v1); and when the working tree is not clean. A second
    complete test-v2 run is refused with the rule R-18."""
    root = make_v2_repo(tmp_path / "a")
    (root / "questions" / "test-v2.jsonl").write_bytes(TEST_V2_SET + b"changed\n")
    with pytest.raises(RunnerError, match="test-v2.jsonl changed after the freeze"):
        run_v2(root, "baseline", stream=no_call)
    assert not (root / "results").exists()

    root = make_v2_repo(tmp_path / "b")
    changed = TEST_V2_SET + b"changed\n"
    (root / "questions" / "test-v2.jsonl").write_bytes(changed)
    (root / "eval" / "frozen-test-v2.sha256").write_text(
        f"{sha256(changed)}  questions/test-v2.jsonl\n", encoding="utf-8"
    )
    git(root, "commit", "-q", "-am", "change test-v2")
    with pytest.raises(RunnerError, match="test-v2.jsonl is not the file of the tag"):
        run_v2(root, "baseline", stream=no_call)
    assert not (root / "results").exists()

    root = make_v2_repo(tmp_path / "c")
    (root / "config" / "fixed.yaml").write_bytes(b"top_k: 5\n")
    git(root, "commit", "-q", "-am", "change fixed")
    with pytest.raises(
        RunnerError, match="config/fixed.yaml is not the file of the tag fixed-v1"
    ):
        run_v2(root, "fixed", stream=no_call)
    assert not (root / "results").exists()
    (root / "new.txt").write_bytes(b"x")
    with pytest.raises(RunnerError, match="clean working tree.*new.txt"):
        run_v2(root, "fixed-v2", stream=no_call)
    assert not (root / "results").exists()

    root = make_v2_repo(tmp_path / "d")
    assert run_v2(root, "fixed-v2").answered_now == 3
    with pytest.raises(RunnerError, match="a complete test run exists.*R-18"):
        run_v2(root, "fixed-v2", stream=no_call)


def test_changed_commit_or_config_is_refused(tmp_path, caplog):
    """T-runner-08: D-new-eval-02: an incomplete run continues only with the same
    version, set, commit, config and question file; a change stops the run unless
    --force (on dev, the forced run logs INFO, also with no old results); a
    run.json that is not correct, a copied run.json, or outputs.jsonl with no
    run.json stops the run."""
    root = make_root(tmp_path)
    caplog.set_level("INFO")
    assert run_fake(root, force=True).answered_now == 3
    assert "forced new run; no old results" in caplog.text
    run_dir = root / "results" / "baseline" / "dev"
    record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    record["finished_at"] = None
    (run_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")

    (root / "config" / "baseline.yaml").write_text("top_k: 6\n", encoding="utf-8")
    with pytest.raises(RunnerError, match="different version, set, commit, config"):
        run_fake(root)
    assert run_fake(root, force=True).answered_now == 3
    assert not [r for r in caplog.records if r.levelname == "WARNING"]

    def other_commit(arguments, root):
        return b"" if arguments[0] == "status" else b"beef\n"

    # The forced run is complete; a complete dev run of another commit is reused
    # (D-new-metrics-09, T-runner-13), so make it incomplete again.
    record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    record["finished_at"] = None
    (run_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(RunnerError, match="different version, set, commit"):
        run_fake(root, git_function=other_commit)

    copied = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    copied["set"] = "test"
    (run_dir / "run.json").write_text(json.dumps(copied), encoding="utf-8")
    with pytest.raises(RunnerError, match="different version, set"):
        run_fake(root)
    (run_dir / "run.json").write_text("{}", encoding="utf-8")
    with pytest.raises(RunnerError, match="not a correct run record"):
        run_fake(root)
    (run_dir / "run.json").unlink()
    with pytest.raises(RunnerError, match="exists with no run.json"):
        run_fake(root)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("not json\n", "line 1: not a correct line", id="not-json"),
        pytest.param(
            '{"id": "d-x-09", "asker_region": null, "question": "Q?", "result": {}}\n',
            "line 1: id 'd-x-09' is not in the set",
            id="unknown-id",
        ),
        pytest.param(
            "SAVED\nSAVED\n", "line 2: id 'd-single-01' is two times", id="dup"
        ),
        pytest.param(
            '{"id": "d-single-01", "asker_region": "GB", "question": "Q?",'
            ' "result": {"answer": "x"}}\n',
            "line 1 \\(d-single-01\\): contract: ",
            id="bad-result",
        ),
    ],
)
def test_wrong_saved_lines_stop_the_run(tmp_path, text, message):
    """T-runner-09: Card RAG 5.1: a saved outputs.jsonl line that is not a correct
    line, has an id that is not in the set, repeats an id, or holds a result that
    breaks the contract stops the run with the line number."""
    root = make_root(tmp_path)
    run_fake(root)
    run_dir = root / "results" / "baseline" / "dev"
    saved = (run_dir / "outputs.jsonl").read_text(encoding="utf-8").splitlines()[0]
    (run_dir / "outputs.jsonl").write_text(
        text.replace("SAVED", saved), encoding="utf-8"
    )
    with pytest.raises(RunnerError, match=message):
        run_fake(root)


@pytest.mark.parametrize(
    "arguments",
    [
        [],
        ["baseline"],
        ["baseline", "train"],
        ["a", "b", "c"],
        ["baseline", "dev", "--force", "--force"],
    ],
)
def test_command_usage(tmp_path, arguments, capsys):
    """T-runner-10: Runner command: wrong arguments print the usage on stderr and
    give exit code 2, before the run starts (a root that does not exist is not
    read)."""
    assert main(arguments, root=tmp_path / "missing") == 2
    assert "usage:" in capsys.readouterr().err


def test_command_errors(tmp_path, caplog, monkeypatch):
    """T-runner-11: Runner command: an unknown version gives exit code 1 and the
    cause; a missing src/ragdemo/pipeline.py gives exit code 1 and names card RAG
    4.6; a correct run gives exit code 0."""
    root = make_root(tmp_path)
    assert main(["fix9", "dev"], root=root) == 1
    assert "runner: no config for version 'fix9'" in caplog.text
    monkeypatch.setattr(runner, "PIPELINE_MODULE", "ragdemo.no_such_pipeline")
    assert main(["baseline", "dev"], root=root) == 1
    assert "pipeline.py does not exist yet (card RAG 4.6)" in caplog.text
    options = {"stream": FakePipeline(root / "config").stream, "git": fake_git}
    assert main(["baseline", "dev"], root=root, questions=loader, **options) == 0


def test_real_dev_set_runs_end_to_end(tmp_path):
    """T-runner-12: Card RAG 5.1 "Done when: dev runs end to end": the questions of
    the real questions/dev.jsonl (read with load_questions against corpus-v1; 35
    since card RAG 3.9, D-new-fixedv1-10) go through the runner and the fake
    pipeline; outputs.jsonl has one line for each, with unique ids that pass the
    contract."""
    count = sum(PLAN_COUNTS["dev"].values())
    results = tmp_path / "results"
    summary = run(
        "baseline",
        "dev",
        root=REPO_ROOT,
        results_root=results,
        stream=FakePipeline(REPO_ROOT / "config").stream,
        git=fake_git,
    )
    assert (summary.questions, summary.answered_now) == (count, count)
    lines = (results / "baseline" / "dev" / "outputs.jsonl").read_text("utf-8")
    parsed = [json.loads(line) for line in lines.splitlines()]
    assert len({line["id"] for line in parsed}) == count
    for line in parsed:
        check_result(line["result"])


def test_complete_dev_run_of_an_older_commit_is_reused(tmp_path, caplog):
    """T-runner-13: Owner choice of 2026-12-04 (card RAG 5.8 "Done when": make eval
    on the saved dev run): a complete dev run that differs only in the commit is
    reused with no answer() call and the old run.json; a changed config still
    stops; an incomplete run of another commit still stops."""
    root = make_root(tmp_path)
    assert run_fake(root).answered_now == 3
    before = read_record(root)

    def other_commit(arguments, root):
        return b"" if arguments[0] == "status" else b"beef\n"

    caplog.set_level("INFO")
    summary = run_fake(root, stream=no_call, git_function=other_commit)
    assert (summary.answered_now, summary.done_before) == (0, 3)
    assert read_record(root) == before
    assert (
        "runner: results/baseline/dev: a complete run of commit c0ffee exists; no "
        "answer() call (use --force for a new run at this commit)"
    ) in caplog.text

    (root / "config" / "baseline.yaml").write_text("top_k: 6\n", encoding="utf-8")
    with pytest.raises(RunnerError, match="different version, set, commit, config"):
        run_fake(root, stream=no_call, git_function=other_commit)

    (root / "config" / "baseline.yaml").write_text("top_k: 4\n", encoding="utf-8")
    record = read_record(root)
    record["finished_at"] = None
    (root / "results" / "baseline" / "dev" / "run.json").write_text(
        json.dumps(record), encoding="utf-8"
    )
    with pytest.raises(RunnerError, match="different version, set, commit"):
        run_fake(root, stream=no_call, git_function=other_commit)


class Ticks:
    """A clock that gives 0.25 s more at each call."""

    def __init__(self):
        self.seconds = 0.0

    def __call__(self):
        self.seconds += 0.25
        return self.seconds


def test_first_text_time_comes_from_the_stream(tmp_path):
    """T-runner-15: D-new-fixedv2-07 item C (ARCHITECTURE.md §2.12): the runner
    reads all the events of answer_stream(), saves the result of the `result`
    event and the milliseconds from the start of the call to the first `text`
    event; a stream with no `text` event or no `result` event stops the run with
    RunnerError that names the question id; an event with no type, an unknown
    type or no value for its type stops the run with RunnerError (RULES.md §7,
    code review of RAG 12.5); a saved line with no first_text_ms
    (a run before item C) is accepted and the run continues."""
    root = make_root(tmp_path)
    fake = FakePipeline(root / "config")
    run_fake(root, stream=fake.stream, clock=Ticks())
    lines = read_lines(root)
    # Ticks: the start (0.25 s), the first text piece (0.5 s): 250 ms each time.
    assert [line["first_text_ms"] for line in lines] == [250, 250, 250]
    assert lines[0]["result"] == fake("Question 1?", "GB", "baseline")

    def events_without(kind):
        def stream(question, asker_region=None, version="fixed"):
            events = fake.stream(question, asker_region, version)
            return (event for event in events if event["type"] != kind)

        return stream

    for kind in ("text", "result"):
        other = make_root(tmp_path / kind)
        with pytest.raises(
            RunnerError,
            match=f"runner: d-single-01: the answer stream gave no {kind} event",
        ):
            run_fake(other, stream=events_without(kind))
        assert read_lines(other) == []

    def bad_events(*events):
        def stream(question, asker_region=None, version="fixed"):
            return iter(events)

        return stream

    for name, events in (
        ("no-type", ({"text": "Hi"},)),
        ("unknown", ({"type": "thinking", "thinking": "…"},)),
        ("no-value", ({"type": "result"},)),
    ):
        other = make_root(tmp_path / name)
        with pytest.raises(
            RunnerError,
            match="runner: d-single-01: the answer stream gave an event that is "
            "not sources, text or result with its value",
        ):
            run_fake(other, stream=bad_events(*events))
        assert read_lines(other) == []

    old = make_root(tmp_path / "old")
    with pytest.raises(RuntimeError, match="API down"):
        run_fake(old, stream=stop_on_second(old))
    path = old / "results" / "baseline" / "dev" / "outputs.jsonl"
    saved = json.loads(path.read_text(encoding="utf-8"))
    del saved["first_text_ms"]
    path.write_text(json.dumps(saved) + "\n", encoding="utf-8")
    assert run_fake(old).answered_now == 2
    assert "first_text_ms" not in read_lines(old)[0]
