"""Tests of the showcase command (PLAN.md R-19, D-new-showcase-01,
ARCHITECTURE.md §2.41). IDs T-showcase-01 and later."""

import json

import pytest

from ragdemo import showcase
from ragdemo.showcase import (
    COPIES,
    MARK,
    SETS,
    ShowcaseError,
    build,
    check_source,
    label,
    main,
    rows,
)


def score(qid, kind, correctness="correct", refusal="answered", region=None):
    answerable = kind != "unanswerable"
    return {
        "id": qid,
        "kind": kind,
        "answerable": answerable,
        "correctness": {"label": correctness, "reason": f"reason {qid}"}
        if answerable
        else None,
        "refusal": {"label": refusal, "reason": f"refusal reason {qid}"},
        "region": {"label": region, "reason": "r"} if region else None,
    }


QUESTIONS = [
    {
        "id": "q-trap-01",
        "kind": "trap",
        "asker_region": "NI",
        "question": "Cap in Newry?",
        "gold_answer": "£783.",
    },
    {
        "id": "q-single-01",
        "kind": "single",
        "asker_region": "GB",
        "question": "Break | Leeds?",
        "gold_answer": "20 minutes.",
    },
    {
        "id": "q-unanswerable-01",
        "kind": "unanswerable",
        "asker_region": None,
        "question": "Uniform?",
        "gold_answer": "Not covered.",
    },
]
SCORES = {
    "baseline": [
        score("q-trap-01", "trap", "wrong", region="wrong_region"),
        score("q-single-01", "single"),
        score("q-unanswerable-01", "unanswerable", refusal="hedged"),
    ],
    "fixed": [
        score("q-trap-01", "trap", "correct", refusal="refused", region="right_region"),
        score("q-single-01", "single", "partial"),
        score("q-unanswerable-01", "unanswerable", refusal="refused"),
    ],
    "fixed-v2": [
        score("q-trap-01", "trap", "correct", region="right_region"),
        score("q-single-01", "single", "wrong"),
        score("q-unanswerable-01", "unanswerable", refusal="refused"),
    ],
}


def write_lines(path, items):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(item) + "\n" for item in items), encoding="utf-8"
    )


def make_root(tmp_path, extra_text=""):
    """A repository with two sets of three questions, the scores and answers of each
    version, and each copied file."""
    root = tmp_path / "repo"
    for source, _ in COPIES:
        path = root / source
        path.parent.mkdir(parents=True, exist_ok=True)
        video = "Video: {video}\n" if source == "showcase/README.md" else ""
        path.write_text(f"# {source}\n{video}{extra_text}", encoding="utf-8")
    for set_name, (versions, _) in SETS.items():
        write_lines(root / "questions" / f"{set_name}.jsonl", QUESTIONS)
        for version in versions:
            folder = root / "results" / version / set_name
            write_lines(folder / "scores.jsonl", SCORES[version])
            write_lines(
                folder / "outputs.jsonl",
                [
                    {
                        "id": q["id"],
                        "result": {
                            "answer": f"answer of {version} to {q['id']}\nsecond line"
                        },
                    }
                    for q in QUESTIONS
                ],
            )
    return root


def test_label_unanswerable():
    """T-showcase-01: R-02: an unanswerable question passes only when it is refused;
    the label is the refusal label."""
    assert label(score("u", "unanswerable", refusal="refused")) == ("refused", False)
    assert label(score("u", "unanswerable", refusal="hedged")) == ("hedged", True)


def test_label_answerable():
    """T-showcase-02: R-04 and R-02: an answerable question passes only when it is
    correct, with no wrong region and no false refusal; each problem is named."""
    assert label(score("a", "trap", region="right_region")) == ("correct", False)
    assert label(score("a", "trap", "wrong", region="wrong_region")) == (
        "wrong, wrong region",
        True,
    )
    assert label(score("a", "single", refusal="refused")) == (
        "correct, false refusal",
        True,
    )
    assert label(score("a", "single", "partial")) == ("partial", True)


def test_build_writes_each_file(tmp_path):
    """T-showcase-03: R-19: build writes each copied file, a question table and a
    failure file for each set, and the mark file; it returns their paths."""
    root = make_root(tmp_path)
    out = tmp_path / "out"
    written = build(out, root)
    expected = (
        {target for _, target in COPIES}
        | {f"results/{s}.md" for s in SETS}
        | {f"results/failures-{s}.md" for s in SETS}
    )
    assert set(written) == expected
    for name in expected:
        assert (out / name).is_file()
    assert (out / MARK).is_file()
    assert (out / "README.md").read_text(encoding="utf-8") == (
        "# showcase/README.md\nVideo: not published yet\n"
    )


def test_question_table_counts_come_from_scores(tmp_path):
    """T-showcase-04: R-10: each label and each pass count of the question table
    comes from scores.jsonl; a failed label is bold; a | in a question is escaped."""
    root = make_root(tmp_path)
    build(tmp_path / "out", root)
    text = (tmp_path / "out" / "results" / "test-v2.md").read_text(encoding="utf-8")
    assert (
        "| `q-trap-01` | trap | NI | Cap in Newry? | **wrong, wrong region** | **correct, false refusal** | correct |"
        in text
    )
    assert "Break \\| Leeds?" in text
    assert (
        "| `q-unanswerable-01` | unanswerable | none | Uniform? | **hedged** | refused | refused |"
        in text
    )
    assert "Passed answers: `baseline` 1/3, `fixed` 1/3, `fixed-v2` 2/3." in text


def test_failure_file_has_each_failed_answer_only(tmp_path):
    """T-showcase-05: R-19 (failures included): the failure file of a set gives each
    failed answer of its published version, with the question, the gold answer, the
    answer text and the judge's reason, and no passed answer."""
    root = make_root(tmp_path)
    build(tmp_path / "out", root)
    text = (tmp_path / "out" / "results" / "failures-test-v2.md").read_text(
        encoding="utf-8"
    )
    assert "1 of 3 answers failed." in text
    assert "## `q-single-01` (single, GB): wrong" in text
    assert "**Gold answer.** 20 minutes." in text
    assert "> answer of fixed-v2 to q-single-01\n> second line" in text
    assert "**Judge's reason.** reason q-single-01" in text
    assert "q-trap-01" not in text
    fixed = (tmp_path / "out" / "results" / "failures-test.md").read_text(
        encoding="utf-8"
    )
    assert "## `q-trap-01` (trap, NI): correct, false refusal" in fixed
    assert "answer of fixed to q-trap-01" in fixed


@pytest.mark.parametrize(
    "text, kind",
    [
        ("write to team@example.com", "an email address"),
        ("call 0300 123 4567", "a telephone number"),
        ("call +44 28 9032 1442", "a telephone number"),
    ],
)
def test_contact_details_stop_the_build(tmp_path, text, kind):
    """T-showcase-06: R-13: an email address or a telephone number in a showcase
    text stops the build with the module, the file and the cause; nothing is written."""
    root = make_root(tmp_path, extra_text=text)
    out = tmp_path / "out"
    with pytest.raises(ShowcaseError, match=f"showcase: .* holds {kind}"):
        build(out, root)
    assert not out.exists()


@pytest.mark.parametrize(
    "source",
    [
        "src/ragdemo/pipeline.py",
        "prompts/fixed.txt",
        "config/fixed-v2.yaml",
        "data/topics.csv",
        ".env",
    ],
)
def test_code_and_configuration_are_refused(source):
    """T-showcase-07: R-19 (no source code): a source in a code, prompt,
    configuration or data folder is refused."""
    with pytest.raises(ShowcaseError, match="not showcase text"):
        check_source(source)


def test_copies_hold_no_code():
    """T-showcase-08: R-19: no entry of COPIES is code, a prompt or configuration."""
    for source, _ in COPIES:
        check_source(source)


def test_folder_with_other_files_is_kept(tmp_path):
    """T-showcase-09: a folder with files and no mark file stops the build, and its
    files stay (a wrong path loses no file)."""
    root = make_root(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    (out / "notes.txt").write_text("keep", encoding="utf-8")
    with pytest.raises(ShowcaseError, match="no .showcase file"):
        build(out, root)
    assert (out / "notes.txt").read_text(encoding="utf-8") == "keep"


def test_second_build_replaces_old_files_and_keeps_git(tmp_path):
    """T-showcase-10: a second build removes the files of the first one and keeps `.git`."""
    root = make_root(tmp_path)
    out = tmp_path / "out"
    build(out, root)
    (out / ".git").mkdir()
    (out / ".git" / "HEAD").write_text("ref", encoding="utf-8")
    (out / "old.md").write_text("old", encoding="utf-8")
    (out / MARK).write_text("mark", encoding="utf-8")
    build(out, root)
    assert not (out / "old.md").exists()
    assert (out / ".git" / "HEAD").read_text(encoding="utf-8") == "ref"
    assert (out / "results" / "test.md").is_file()


def test_missing_score_stops(tmp_path):
    """T-showcase-11: a question with no score of a version stops the build with the
    module, the version and the question ID."""
    root = make_root(tmp_path)
    write_lines(
        root / "results" / "fixed" / "test" / "scores.jsonl", SCORES["fixed"][:2]
    )
    with pytest.raises(
        ShowcaseError, match="showcase: fixed has no score for q-unanswerable-01"
    ):
        rows("test", root)


def test_main_usage_and_error(tmp_path, monkeypatch, capsys):
    """T-showcase-12: the command needs one argument (exit code 2 with the usage);
    a ShowcaseError gives exit code 1."""
    assert main([]) == 2
    assert "usage: python -m ragdemo.showcase" in capsys.readouterr().err
    monkeypatch.setattr(showcase, "REPO_ROOT", tmp_path / "empty")
    monkeypatch.setattr(
        showcase,
        "build",
        lambda folder, video=None: (_ for _ in ()).throw(ShowcaseError("showcase: x")),
    )
    assert main([str(tmp_path / "out")]) == 1


def test_video_link_goes_into_the_readme(tmp_path):
    """T-showcase-13: R-19 (video plus showcase): the video link replaces the
    `{video}` field of the README; a README with no field stops the build."""
    root = make_root(tmp_path)
    build(tmp_path / "out", root, video="https://example.org/v")
    text = (tmp_path / "out" / "README.md").read_text(encoding="utf-8")
    assert text == "# showcase/README.md\nVideo: https://example.org/v\n"
    (root / "showcase" / "README.md").write_text("# no field\n", encoding="utf-8")
    with pytest.raises(ShowcaseError, match="has no {video} field"):
        build(tmp_path / "out", root)


def test_template_files_are_replaced(tmp_path):
    """T-showcase-14: D-new-showcase-01: a clone of the company template with its
    `.claude/` and `.github/` removed (README.md, .editorconfig, .gitattributes,
    .git) is accepted with no mark file; its README is replaced."""
    root = make_root(tmp_path)
    out = tmp_path / "out"
    (out / ".git").mkdir(parents=True)
    for name in ("README.md", ".editorconfig", ".gitattributes"):
        (out / name).write_text("template", encoding="utf-8")
    build(out, root)
    assert (out / "README.md").read_text(encoding="utf-8").startswith("# showcase/")
    assert (out / ".editorconfig").read_text(encoding="utf-8") == "# .editorconfig\n"
    assert (out / ".git").is_dir()


def test_template_with_company_files_is_refused(tmp_path):
    """T-showcase-15: D-new-showcase-01: a folder that still has the company
    `.claude/` or `.github/` folder stops the build and names them."""
    root = make_root(tmp_path)
    out = tmp_path / "out"
    (out / ".claude").mkdir(parents=True)
    (out / ".github").mkdir()
    with pytest.raises(ShowcaseError, match=r"\(\.claude, \.github\)"):
        build(out, root)
    assert (out / ".claude").is_dir()
