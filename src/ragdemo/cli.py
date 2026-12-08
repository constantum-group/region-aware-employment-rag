"""The command line: `ragdemo ask "question" --region NI --version baseline`.

The contract is in ARCHITECTURE.md §2.16.
"""

from __future__ import annotations

import argparse
import logging
from typing import Any

from ragdemo.command import run_command
from ragdemo.contract import DEFAULT_VERSION, AnswerInputError
from ragdemo.costs import CostsError
from ragdemo.generate.baseline import GenerateError
from ragdemo.index.context import ContextError
from ragdemo.index.embed import EmbedError
from ragdemo.ingest.raw import REGIONS
from ragdemo.pipeline import answer
from ragdemo.settings import SettingsError


def parser() -> argparse.ArgumentParser:
    commands = argparse.ArgumentParser(prog="ragdemo")
    actions = commands.add_subparsers(dest="command", required=True)
    ask = actions.add_parser("ask", help="answer one question")
    ask.add_argument("question")
    ask.add_argument("--region", choices=REGIONS, help="the region of the asker")
    ask.add_argument("--version", default=DEFAULT_VERSION, help="config/<version>.yaml")
    return commands


def show(result: dict[str, Any]) -> str:
    """The result as text: the answer, the sources, then one line of numbers."""
    sources = [
        f"[{number}] {source['url']}"
        for number, source in enumerate(result["sources"], start=1)
    ]
    numbers = (
        f"refused={result['refused']} tokens={result['tokens']} "
        f"cost_usd={result['cost_usd']:.6f} latency_ms={result['latency_ms']}"
    )
    return "\n".join([result["answer"], "", "Sources:", *sources, "", numbers])


def main(arguments: list[str] | None = None) -> int:
    """Answer the question and print the result. A wrong argument exits with
    code 2 (argparse); a known error is logged and exits with code 1."""
    commands = parser()
    parsed = commands.parse_args(arguments)
    return run_command(
        [],
        commands.format_usage(),
        lambda: print(show(answer(parsed.question, parsed.region, parsed.version))),
        (
            AnswerInputError,
            SettingsError,
            CostsError,
            EmbedError,
            GenerateError,
            ContextError,
        ),
        logging.getLogger(__name__),
    )
