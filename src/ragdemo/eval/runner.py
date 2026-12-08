"""The eval runner: run each question of a set through the pipeline and save the raw
results (card RAG 5.1, brief §5.7).

Usage: uv run --locked python -m ragdemo.eval.runner VERSION SET [--force]

The runner gets each answer through `answer_stream()`, the stream path of the app
(R-17: the steps and the result of `answer()`), and measures the time to the first
text piece (D-new-fixedv2-07 item C). The results go to
`results/<version>/<set>/outputs.jsonl`, one line for each
question, and the run record to `results/<version>/<set>/run.json`. A run continues
where it stopped. Before a run on a test set (`test` or `test-v2`), the runner
checks that the set is the frozen one and refuses a second complete run of the same
version (R-08, R-18, D-new-eval-02). On `test-v2` the config of the version must be
the file of its tag (D-new-testv2-01). The contract is in ARCHITECTURE.md §2.12.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import logging
import subprocess
import sys
import time
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NamedTuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ragdemo.command import ERROR_EXIT_CODE, USAGE_EXIT_CODE
from ragdemo.contract import ContractError, StreamFunction, check_result
from ragdemo.eval.frozen import FROZEN_FILES, FrozenError, check_frozen
from ragdemo.eval.questions import (
    SETS,
    Question,
    QuestionsError,
    SetName,
    load_questions,
)
from ragdemo.files import REPO_ROOT, problems, sha256, write_atomic
from ragdemo.ingest.raw import Region

logger = logging.getLogger(__name__)


class TestSet(NamedTuple):
    """A frozen test set: the tag of its question file, the plan rule, and each
    version that runs on it, with the tag whose config file it must use (None: no
    config check)."""

    frozen_tag: str
    rule: str
    versions: dict[str, str | None]


TEST_SETS = {
    "test": TestSet("test-set-frozen", "R-08", {"baseline": None, "fixed": None}),
    # The code at baseline-v1 and fixed-v1 cannot read test-v2, so each version runs
    # with this code and the config file of its tag (D-new-testv2-01).
    "test-v2": TestSet(
        "test-v2-frozen",
        "R-18",
        {"baseline": "baseline-v1", "fixed": "fixed-v1", "fixed-v2": "fixed-v2"},
    ),
}
TEST_VERSIONS = tuple(TEST_SETS["test"].versions)
PIPELINE_MODULE = "ragdemo.pipeline"
RESULTS_FOLDER = "results"
OUTPUTS_FILE = "outputs.jsonl"
RUN_FILE = "run.json"
SUPERSEDED_FOLDER = "superseded"
USAGE = (
    "usage: uv run --locked python -m ragdemo.eval.runner VERSION SET [--force]"
    " (SET is dev, test or test-v2)"
)

# git(arguments, root) -> stdout. It raises RunnerError when git fails.
GitFunction = Callable[[list[str], Path], bytes]
QuestionLoader = Callable[[str, Path], list[Question]]


class RunnerError(Exception):
    """The runner cannot start or continue a run. The text starts with `runner: `
    and gives the cause."""


class RunRecord(BaseModel):
    """The record of one run (`run.json`)."""

    model_config = ConfigDict(extra="forbid", strict=True)

    version: str
    set: SetName
    git_commit: str
    changed_files: list[str]
    config_sha256: str
    questions_sha256: str
    started_at: datetime
    finished_at: datetime | None
    forced: bool


class OutputLine(BaseModel):
    """One line of `outputs.jsonl`: the question, the raw `answer()` result, and
    the time from the start of the call to the first text piece. A line of a run
    before D-new-fixedv2-07 has no `first_text_ms`."""

    model_config = ConfigDict(extra="forbid", strict=True)

    id: str
    asker_region: Region | None
    question: str
    result: dict
    first_text_ms: int | None = Field(default=None, ge=0)


class Timed(NamedTuple):
    """The `result` event of one answer stream and the milliseconds to its first
    `text` event; None when the stream did not give it."""

    result: dict | None
    first_text_ms: int | None


class RunSummary(NamedTuple):
    questions: int
    answered_now: int
    done_before: int
    refused_now: int
    cost_usd_now: float


def run_git(arguments: list[str], root: Path) -> bytes:
    """Run git in `root` and return its stdout. A non-zero exit raises RunnerError."""
    completed = subprocess.run(
        ["git", *arguments], cwd=root, capture_output=True, check=False
    )
    if completed.returncode != 0:
        error_text = completed.stderr.decode("utf-8", "replace").strip()
        raise RunnerError(f"runner: git {' '.join(arguments)}: {error_text}")
    return completed.stdout


def pipeline_stream() -> StreamFunction:
    """The real `answer_stream()` of `src/ragdemo/pipeline.py` (ARCHITECTURE.md
    §2.37), with no retry (RULES.md §7)."""
    if importlib.util.find_spec(PIPELINE_MODULE) is None:
        raise RunnerError(
            "runner: src/ragdemo/pipeline.py does not exist yet (card RAG 4.6)"
        )
    return importlib.import_module(PIPELINE_MODULE).answer_stream


# The event types of answer_stream() (§2.37). Each event holds its value under the
# key of its type: {"type": "text", "text": ...}.
STREAM_EVENTS = ("sources", "text", "result")


def measure(
    question_id: str,
    events: Iterable[dict[str, Any]],
    start: float,
    clock: Callable[[], float],
) -> Timed:
    """Read all the events of one answer stream. The time of the first `text`
    event is `clock()` minus `start`, in whole milliseconds. An event with no
    `type`, an unknown `type`, or no value key for its type (§2.37) stops the run."""
    result = first_text_ms = None
    for event in events:
        kind = event.get("type")
        if kind not in STREAM_EVENTS or kind not in event:
            raise RunnerError(
                f"runner: {question_id}: the answer stream gave an event that is "
                f"not sources, text or result with its value: {sorted(event)}"
            )
        if kind == "text" and first_text_ms is None:
            first_text_ms = round((clock() - start) * 1000)
        elif kind == "result":
            result = event["result"]
    return Timed(result, first_text_ms)


def changed_files(root: Path, git: GitFunction) -> list[str]:
    """The paths that `git status` shows as changed or new, outside `results/`.

    It uses the NUL-separated form, so a path with a space or a non-ASCII
    character is not quoted, and both paths of a rename or a copy are checked.
    """
    output = git(["status", "--porcelain", "-z", "--untracked-files=all"], root)
    entries = output.decode("utf-8", "replace").split("\0")
    paths: list[str] = []
    index = 0
    while index < len(entries) and entries[index]:
        entry = entries[index]
        paths.append(entry[3:])
        if entry[0] in "RC":
            index += 1
            paths.append(entries[index])
        index += 1
    return [path for path in paths if not path.startswith(f"{RESULTS_FOLDER}/")]


def _load_questions(set_name: str, root: Path) -> list[Question]:
    return load_questions(set_name, root=root)


def run(
    version: str,
    set_name: str,
    *,
    force: bool = False,
    root: Path = REPO_ROOT,
    results_root: Path | None = None,
    stream: StreamFunction | None = None,
    git: GitFunction = run_git,
    questions: QuestionLoader = _load_questions,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    clock: Callable[[], float] = time.perf_counter,
) -> RunSummary:
    """Run each question of `set_name` that has no saved result through
    `answer_stream()` (`stream`), and save the result and the first-text time.

    `root` holds `config/`, `questions/` and `eval/`. The results go under
    `results_root` (default: `root/results`).
    """
    if set_name not in SETS:
        raise RunnerError(f"runner: unknown set {set_name!r} (dev, test or test-v2)")
    config_path = root / "config" / f"{version}.yaml"
    if not version or "/" in version or "\\" in version or not config_path.is_file():
        raise RunnerError(
            f"runner: no config for version {version!r} (config/{version}.yaml)"
        )
    test_set = TEST_SETS.get(set_name)
    if test_set is not None and version not in test_set.versions:
        raise RunnerError(
            f"runner: version {version!r} cannot run on the {set_name} set; only "
            f"{', '.join(test_set.versions)} run on it ({test_set.rule})"
        )
    stream_function = pipeline_stream() if stream is None else stream
    changed = changed_files(root, git)
    if test_set is not None:
        _check_test_set(root, git, changed, set_name, version)
    try:
        question_list = questions(set_name, root)
    except QuestionsError as cause:
        raise RunnerError(f"runner: {cause}") from cause

    run_dir = (results_root or root / RESULTS_FOLDER) / version / set_name
    label = f"{RESULTS_FOLDER}/{version}/{set_name}"
    current = RunRecord(
        version=version,
        set=set_name,
        git_commit=git(["rev-parse", "HEAD"], root).decode("ascii").strip(),
        changed_files=changed,
        config_sha256=sha256(config_path.read_bytes()),
        questions_sha256=sha256(
            (root / "questions" / f"{set_name}.jsonl").read_bytes()
        ),
        started_at=now(),
        finished_at=None,
        forced=force,
    )
    record = _start_record(run_dir, label, current, force, now)
    done = _read_outputs(run_dir / OUTPUTS_FILE, label, question_list)

    answered = refused = 0
    cost = 0.0
    with (run_dir / OUTPUTS_FILE).open("a", encoding="utf-8", newline="\n") as file:
        for question in question_list:
            if question.id in done:
                continue
            start = clock()
            events = stream_function(question.question, question.asker_region, version)
            raw, first_text_ms = measure(question.id, events, start, clock)
            if raw is None or first_text_ms is None:
                raise RunnerError(
                    f"runner: {question.id}: the answer stream gave no "
                    f"{'result' if raw is None else 'text'} event"
                )
            try:
                result = check_result(raw)
            except ContractError as cause:
                raise RunnerError(f"runner: {question.id}: {cause}") from cause
            line = OutputLine(
                id=question.id,
                asker_region=question.asker_region,
                question=question.question,
                result=raw,
                first_text_ms=first_text_ms,
            )
            file.write(json.dumps(line.model_dump(), ensure_ascii=False) + "\n")
            file.flush()
            answered += 1
            refused += result.refused
            cost += result.cost_usd

    if record.finished_at is None:
        finished = record.model_copy(update={"finished_at": now()})
        data = (finished.model_dump_json(indent=2) + "\n").encode()
        write_atomic(run_dir / RUN_FILE, data)
    summary = RunSummary(
        len(question_list), answered, len(question_list) - answered, refused, cost
    )
    logger.info(
        "runner: %s: %d questions: %d answered now (%d of them refused with the "
        "exact sentence, USD %.6f), %d done before",
        label,
        summary.questions,
        summary.answered_now,
        summary.refused_now,
        summary.cost_usd_now,
        summary.done_before,
    )
    return summary


def _check_test_set(
    root: Path, git: GitFunction, changed: list[str], set_name: str, version: str
) -> None:
    """Stop unless the test set is the frozen one, the config of the version is
    the file of its tag (test-v2), and the working tree is clean outside
    `results/` (D-new-eval-02, D-new-testv2-01)."""
    test_set = TEST_SETS[set_name]
    try:
        check_frozen(root, set_name)
    except FrozenError as cause:
        raise RunnerError(f"runner: {cause}") from cause
    _check_tagged(root, git, FROZEN_FILES[set_name][1], test_set.frozen_tag)
    config_tag = test_set.versions[version]
    if config_tag is not None:
        _check_tagged(root, git, Path("config") / f"{version}.yaml", config_tag)
    if changed:
        raise RunnerError(
            "runner: a test run needs a clean working tree outside results/; "
            f"changed: {', '.join(changed)}"
        )


def _check_tagged(root: Path, git: GitFunction, path: Path, tag: str) -> None:
    """Stop unless the file `path` is, byte for byte, the file of `tag`."""
    tagged = git(["show", f"{tag}:{path.as_posix()}"], root)
    if (root / path).read_bytes() != tagged:
        raise RunnerError(f"runner: {path.as_posix()} is not the file of the tag {tag}")


def _start_record(
    run_dir: Path,
    label: str,
    current: RunRecord,
    force: bool,
    now: Callable[[], datetime],
) -> RunRecord:
    """Return the record of this run, and write it. Refuse a run that the rules do
    not permit; with `force`, move the old results away first."""
    record_path = run_dir / RUN_FILE
    outputs_path = run_dir / OUTPUTS_FILE
    if force:
        level = logging.WARNING if current.set in TEST_SETS else logging.INFO
        moved_text = "no old results"
        if record_path.is_file() or outputs_path.is_file():
            stamp = now().strftime("%Y%m%dT%H%M%S%fZ")
            moved = run_dir / SUPERSEDED_FOLDER / stamp
            moved.mkdir(parents=True)
            # The outputs move first: after a stop between the two moves, the old
            # run.json stays and still refuses a second test run.
            for path in (outputs_path, record_path):
                if path.is_file():
                    path.rename(moved / path.name)
            moved_text = f"the old results are in {label}/{SUPERSEDED_FOLDER}/{stamp}"
        logger.log(level, "runner: %s: forced new run; %s", label, moved_text)
    elif record_path.is_file():
        old = _read_record(record_path, label)
        differing = _differing_keys(old, current)
        if old.finished_at is not None and current.set in TEST_SETS:
            raise RunnerError(
                f"runner: {label}: a complete test run exists (commit "
                f"{old.git_commit}, finished {old.finished_at.isoformat()}); "
                "the test set runs one time for each version "
                f"({TEST_SETS[current.set].rule}); a second run needs --force"
            )
        # A complete test run stopped above, so this is a dev run.
        if differing == {"git_commit"} and old.finished_at is not None:
            # A complete dev run gets no new answer, so answers of two commits
            # cannot mix. Committed results (D-new-metrics-04) move HEAD after
            # each run; without this, `make eval` stops on each saved run.
            logger.info(
                "runner: %s: a complete run of commit %s exists; no answer() call "
                "(use --force for a new run at this commit)",
                label,
                old.git_commit[:7],
            )
            return old
        if differing:
            raise RunnerError(
                f"runner: {label}: the saved results come from a different version, "
                "set, commit, config or question file; use --force to start again"
            )
        return old
    elif outputs_path.is_file():
        raise RunnerError(
            f"runner: {label}: {OUTPUTS_FILE} exists with no {RUN_FILE}; "
            "use --force to start again"
        )
    run_dir.mkdir(parents=True, exist_ok=True)
    write_atomic(record_path, (current.model_dump_json(indent=2) + "\n").encode())
    return current


def _differing_keys(old: RunRecord, current: RunRecord) -> set[str]:
    """The keys of the run that differ between two records. `changed_files` and
    the times are not keys of the run."""
    keys = ("version", "set", "git_commit", "config_sha256", "questions_sha256")
    return {key for key in keys if getattr(old, key) != getattr(current, key)}


def _read_record(path: Path, label: str) -> RunRecord:
    try:
        return RunRecord.model_validate_json(path.read_bytes())
    except ValidationError as cause:
        raise RunnerError(
            f"runner: {label}/{RUN_FILE}: not a correct run record: {problems(cause)}"
        ) from cause


def _read_outputs(path: Path, label: str, question_list: list[Question]) -> set[str]:
    """The ids that have a saved result. A wrong line stops the run."""
    if not path.is_file():
        return set()
    known = {question.id for question in question_list}
    done: set[str] = set()
    lines = path.read_text(encoding="utf-8").split("\n")
    if lines[-1] == "":
        lines.pop()
    for number, text in enumerate(lines, start=1):
        where = f"runner: {label}/{OUTPUTS_FILE} line {number}"
        try:
            line = OutputLine.model_validate_json(text)
        except ValidationError as cause:
            raise RunnerError(
                f"{where}: not a correct line: {problems(cause)}"
            ) from cause
        if line.id not in known:
            raise RunnerError(f"{where}: id {line.id!r} is not in the set")
        if line.id in done:
            raise RunnerError(f"{where}: id {line.id!r} is two times in the file")
        try:
            check_result(line.result)
        except ContractError as cause:
            raise RunnerError(f"{where} ({line.id}): {cause}") from cause
        done.add(line.id)
    return done


def main(arguments: list[str], **options: object) -> int:
    """The command. Exit code 0, 1 for an error of the runner, 2 for wrong
    arguments. `options` go to `run` (the tests give a temporary root)."""
    force = "--force" in arguments
    names = [argument for argument in arguments if argument != "--force"]
    if len(names) != 2 or arguments.count("--force") > 1 or names[1] not in SETS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT_CODE
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run(names[0], names[1], force=force, **options)
    except RunnerError as problem:
        logger.error("%s", problem)
        return ERROR_EXIT_CODE
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
