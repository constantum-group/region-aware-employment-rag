"""Tests of the freeze check of the test set (card RAG 3.8, ARCHITECTURE.md §2.10)."""

from __future__ import annotations

import pytest

from ragdemo.eval.frozen import FrozenError, check_frozen, main
from ragdemo.files import sha256

TEST_SET = b'{"id": "t-single-01"}\n'


def make_root(tmp_path, frozen_text=None, test_bytes=TEST_SET):
    (tmp_path / "questions").mkdir()
    (tmp_path / "eval").mkdir()
    if test_bytes is not None:
        (tmp_path / "questions" / "test.jsonl").write_bytes(test_bytes)
    if frozen_text is None:
        frozen_text = f"{sha256(TEST_SET)}  questions/test.jsonl\n"
    if frozen_text is not False:
        (tmp_path / "eval" / "frozen.sha256").write_text(frozen_text, encoding="utf-8")
    return tmp_path


def test_unchanged_test_set_passes(tmp_path):
    """T-frozen-01: Freeze contract (ARCHITECTURE.md §2.10): a test set that agrees
    with the sha256sum line in eval/frozen.sha256 passes and gives its hash; the
    binary-mode form "<hash> *questions/test.jsonl" is also accepted."""
    assert check_frozen(make_root(tmp_path)) == sha256(TEST_SET)
    other = tmp_path / "other"
    other.mkdir()
    binary_line = f"{sha256(TEST_SET)} *questions/test.jsonl\n"
    assert check_frozen(make_root(other, frozen_text=binary_line)) == sha256(TEST_SET)


def test_changed_test_set_is_refused(tmp_path):
    """T-frozen-02: Card RAG 3.8 "Done when": a modified test.jsonl stops the check
    with an error that gives the module, the file and the two hashes."""
    root = make_root(tmp_path, test_bytes=TEST_SET + b'{"id": "t-single-02"}\n')
    with pytest.raises(FrozenError) as problem:
        check_frozen(root)
    text = str(problem.value)
    assert text.startswith("frozen: questions/test.jsonl changed after the freeze")
    assert sha256(TEST_SET) in text
    assert sha256(TEST_SET + b'{"id": "t-single-02"}\n') in text


def test_missing_files_are_refused(tmp_path):
    """T-frozen-03: Freeze contract: a missing eval/frozen.sha256 or a missing
    questions/test.jsonl stops the check and names the missing file."""
    with pytest.raises(FrozenError, match="eval/frozen.sha256: file not found"):
        check_frozen(make_root(tmp_path, frozen_text=False))
    other = tmp_path / "other"
    other.mkdir()
    with pytest.raises(FrozenError, match="questions/test.jsonl: file not found"):
        check_frozen(make_root(other, test_bytes=None))


@pytest.mark.parametrize(
    "frozen_text",
    [
        "",
        "not a hash  questions/test.jsonl\n",
        f"{sha256(TEST_SET)}  questions/dev.jsonl\n",
        f"{sha256(TEST_SET)}  questions/test.jsonl\nsecond line\n",
        f"{sha256(TEST_SET).upper()}  questions/test.jsonl\n",
    ],
)
def test_wrong_frozen_file_is_refused(tmp_path, frozen_text):
    """T-frozen-04: Freeze contract: eval/frozen.sha256 must be exactly one
    sha256sum line for questions/test.jsonl; any other text stops the check."""
    with pytest.raises(FrozenError, match="must be one line"):
        check_frozen(make_root(tmp_path, frozen_text=frozen_text))


def test_test_v2_set(tmp_path):
    """T-frozen-06: Card RAG 12.6 (D-new-fixedv2-05): check_frozen(root, "test-v2")
    compares questions/test-v2.jsonl with eval/frozen-test-v2.sha256 and gives its
    hash; a changed test-v2.jsonl stops the check and names that file; a set that
    is not frozen (dev) stops the check with a frozen: error."""
    test_v2 = b'{"id": "v-single-01"}\n'
    (tmp_path / "questions").mkdir()
    (tmp_path / "eval").mkdir()
    (tmp_path / "questions" / "test-v2.jsonl").write_bytes(test_v2)
    (tmp_path / "eval" / "frozen-test-v2.sha256").write_text(
        f"{sha256(test_v2)}  questions/test-v2.jsonl\n", encoding="utf-8"
    )
    assert check_frozen(tmp_path, "test-v2") == sha256(test_v2)
    (tmp_path / "questions" / "test-v2.jsonl").write_bytes(b"changed\n")
    with pytest.raises(FrozenError, match="questions/test-v2.jsonl changed after"):
        check_frozen(tmp_path, "test-v2")
    with pytest.raises(FrozenError, match="frozen: 'dev' is not a frozen test set"):
        check_frozen(tmp_path, "dev")


def test_command_exit_codes(tmp_path, capsys, caplog):
    """T-frozen-05: Freeze command: exit code 0 and an INFO line when the test set
    agrees; exit code 1 and the cause in the log when it changed; exit code 2 for
    an argument."""
    caplog.set_level("INFO")
    assert main([], root=make_root(tmp_path)) == 0
    assert "frozen: questions/test.jsonl agrees with eval/frozen.sha256" in caplog.text
    (tmp_path / "questions" / "test.jsonl").write_bytes(b"changed\n")
    assert main([], root=tmp_path) == 1
    assert "changed after the freeze" in caplog.text
    assert main(["test"], root=tmp_path) == 2
    assert "usage:" in capsys.readouterr().err
