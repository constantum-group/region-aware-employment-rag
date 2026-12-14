"""Print a fixed random sample of the test questions for the spot-check (card RAG 3.7).

Usage: uv run --locked python -m ragdemo.eval.spot_check

The size and the seed of the sample are in `config/questions.yaml`. A person checks
each printed question against the raw page and writes the result in
`questions/spot-check.md`. The contract is in ARCHITECTURE.md §2.9.
"""

from __future__ import annotations

import logging
import random
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from ragdemo.command import command_parser, run_command
from ragdemo.eval.questions import Question, QuestionsError, load_questions
from ragdemo.files import REPO_ROOT, read_yaml_model

logger = logging.getLogger(__name__)

CONFIG_FILE = Path("config") / "questions.yaml"
PARSER = command_parser("ragdemo.eval.spot_check")
USAGE = PARSER.format_usage().strip()


class SpotCheckError(Exception):
    """The config or the test set is not correct. The text gives the file and the
    cause."""


class SpotCheckConfig(BaseModel):
    """The parameters of the spot-check sample (ARCHITECTURE.md §5.3)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    spot_check_size: int = Field(gt=0)
    spot_check_seed: int


def load_config(root: Path = REPO_ROOT) -> SpotCheckConfig:
    """The parameters in `config/questions.yaml`."""
    return read_yaml_model(
        root / CONFIG_FILE,
        SpotCheckConfig,
        f"spot_check: {CONFIG_FILE.as_posix()}",
        SpotCheckError,
    )


def sample(questions: Sequence[Question], size: int, seed: int) -> list[Question]:
    """`size` different questions, drawn with the seed `seed`.

    The questions are sorted by `id` before the draw, so the file order does not
    change the sample. The result is in the order of the draw.
    """
    if size > len(questions):
        raise SpotCheckError(
            f"spot_check: the sample size {size} is larger than the set "
            f"({len(questions)} questions)"
        )
    ordered = sorted(questions, key=lambda question: question.id)
    return random.Random(seed).sample(ordered, size)


def report(questions: Sequence[Question]) -> list[str]:
    """The lines that the command prints for each question of the sample."""
    lines: list[str] = []
    for number, question in enumerate(questions, start=1):
        lines.append(
            f"{number}. {question.id} ({question.kind}, "
            f"asker {question.asker_region or 'none'})"
        )
        lines.append(f"   question: {question.question}")
        lines.append(f"   gold answer: {question.gold_answer}")
        for source in question.gold_sources:
            lines.append(f"   gold source: {source}")
        if question.notes:
            lines.append(f"   notes: {question.notes}")
    return lines


def _run(root: Path) -> None:
    config = load_config(root)
    logger.info(
        "spot_check: parameters: spot_check_size=%d, spot_check_seed=%d",
        config.spot_check_size,
        config.spot_check_seed,
    )
    try:
        questions = load_questions("test", root=root)
    except QuestionsError as cause:
        raise SpotCheckError(f"spot_check: {cause}") from cause
    chosen = sample(questions, config.spot_check_size, config.spot_check_seed)
    for line in report(chosen):
        print(line)


def main(arguments: list[str], *, root: Path = REPO_ROOT) -> int:
    return run_command(
        arguments, PARSER, lambda parsed: _run(root), SpotCheckError, logger
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
