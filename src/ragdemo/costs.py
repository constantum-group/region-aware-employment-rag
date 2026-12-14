"""Log each API call to `logs/calls.jsonl` and give the total spend.

Usage: uv run --locked python -m ragdemo.costs

The contract is in ARCHITECTURE.md §2.7. The prices are in `config/prices.yaml` (§5.2).
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, ClassVar, Literal, NamedTuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from ragdemo.command import command_parser, run_command
from ragdemo.files import REPO_ROOT, problems, read_yaml_model

Purpose = Literal["embed", "answer", "judge", "rerank", "context"]


class CostsError(Exception):
    """The price table, a call or the call log is wrong."""


class ModelPrice(BaseModel):
    """The USD price of 1 million tokens of one model.

    Above `price_input_limit_tokens` input tokens, the provider charges the
    `above_limit_` prices for the full call. No limit: one price for each size.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    input_usd_per_million: float = Field(ge=0)
    output_usd_per_million: float = Field(ge=0)
    price_input_limit_tokens: int | None = Field(gt=0)
    above_limit_input_usd_per_million: float | None = Field(ge=0)
    above_limit_output_usd_per_million: float | None = Field(ge=0)

    @model_validator(mode="after")
    def _limit_has_prices(self) -> ModelPrice:
        given = [
            self.price_input_limit_tokens is not None,
            self.above_limit_input_usd_per_million is not None,
            self.above_limit_output_usd_per_million is not None,
        ]
        if any(given) and not all(given):
            raise ValueError(
                "price_input_limit_tokens and the two above_limit_ prices "
                "must all be set or all be null"
            )
        return self

    def cost(self, input_tokens: int, output_tokens: int) -> float:
        """The USD cost of one call."""
        input_price, output_price = self._rates(input_tokens)
        return (input_tokens * input_price + output_tokens * output_price) / 1_000_000

    def _rates(self, input_tokens: int) -> tuple[float, float]:
        limit = self.price_input_limit_tokens
        if limit is None or input_tokens <= limit:
            return self.input_usd_per_million, self.output_usd_per_million
        return (
            self.above_limit_input_usd_per_million,
            self.above_limit_output_usd_per_million,
        )


class Prices(BaseModel):
    """The price table and the date of its check."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    FILE: ClassVar[Path] = REPO_ROOT / "config" / "prices.yaml"

    checked: date
    models: dict[str, ModelPrice] = Field(min_length=1)

    @classmethod
    def load(cls, path: Path = FILE) -> Prices:
        return read_yaml_model(path, cls, f"costs: {path.name}", CostsError)

    def cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """The USD cost of one call of `model`."""
        price = self.models.get(model)
        if price is None:
            raise CostsError(f"costs: model '{model}' is not in the price table")
        return price.cost(input_tokens, output_tokens)

    def log(self, logger: logging.Logger) -> None:
        logger.info("costs: prices checked=%s", self.checked.isoformat())
        for model, price in self.models.items():
            logger.info("costs: %s %s", model, price.model_dump())


class Call(BaseModel):
    """One line of the call log."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    timestamp: datetime
    purpose: Purpose
    model: str = Field(min_length=1)
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_usd: float = Field(ge=0)
    latency_ms: int = Field(ge=0)


class Spend(NamedTuple):
    calls: int
    usd: float


class CallLog:
    """The append-only log of the API calls. It logs the prices when it is made."""

    FILE: ClassVar[Path] = REPO_ROOT / "logs" / "calls.jsonl"

    def __init__(
        self,
        prices: Prices,
        path: Path = FILE,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        prices.log(logging.getLogger(__name__))
        self.prices = prices
        self.path = path
        self.now = now

    def record(
        self,
        purpose: Purpose,
        model: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: int,
    ) -> Call:
        """Append one call to the log and return it."""
        cost = self.prices.cost(model, input_tokens, output_tokens)
        try:
            call = Call(
                timestamp=self.now(),
                purpose=purpose,
                model=model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost_usd=cost,
                latency_ms=latency_ms,
            )
        except ValidationError as cause:
            raise CostsError(f"costs: wrong call: {problems(cause)}") from cause
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(call.model_dump_json() + "\n")
        return call

    def total(self) -> Spend:
        """The number of calls and their summed cost. No log file: no call."""
        if not self.path.is_file():
            return Spend(0, 0.0)
        usd = 0.0
        lines = self.path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            try:
                usd += Call.model_validate_json(line).cost_usd
            except ValidationError as cause:
                raise CostsError(
                    f"costs: {self.path.name} line {number}: "
                    f"not a correct call line: {problems(cause)}"
                ) from cause
        return Spend(len(lines), usd)


def run(prices_path: Path = Prices.FILE, log_path: Path = CallLog.FILE) -> Spend:
    """Print and return the total spend. Making the log logs the prices."""
    prices = Prices.load(prices_path)
    spend = CallLog(prices, log_path).total()
    print(
        f"costs: calls={spend.calls}, USD {spend.usd:.6f} "
        f"(prices checked {prices.checked.isoformat()})"
    )
    return spend


def main(arguments: list[str], **options: Any) -> int:
    return run_command(
        arguments,
        command_parser("ragdemo.costs"),
        lambda parsed: run(**options),
        CostsError,
        logging.getLogger(__name__),
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
