# Interface of the pipeline

The app and the evaluation use one function: `answer()` in `src/ragdemo/pipeline.py`. The full contract is in `ARCHITECTURE.md` §2.2 (D-new-eval-01). This file gives a summary for the users of the app. If this file and `ARCHITECTURE.md` §2.2 do not agree, `ARCHITECTURE.md` §2.2 is correct.

## Call

```python
from ragdemo.pipeline import answer

result = answer(
    "I work in Belfast. How long is my rest break?",
    asker_region="NI",
    version="baseline",
)
```

| Input | Values |
|---|---|
| `question` | A text that is not empty. |
| `asker_region` | `"GB"`, `"NI"` or `None`. The baseline does not use it. |
| `version` | The name of a file `config/<version>.yaml`: `baseline`, `fixed` (the default), `fix1` to `fix4`. |

A wrong input raises `AnswerInputError` (`pipeline: <cause>`) before any API call. Other errors (settings, index, API) go to the caller with no change. There is no retry.

## Result

A `dict` with exactly these 7 keys:

| Key | Type | Meaning |
|---|---|---|
| `answer` | `str` | The answer text. A refusal is exactly `This isn't covered by these documents.` |
| `sources` | `list` of `{"url", "section", "text"}` | The passages that the answer model got. The baseline gives `section` `""`. |
| `cited` | `list` of `str` | The cited URLs. The baseline gives `[]`. |
| `refused` | `bool` | `True` only when `answer` is the exact refusal text. |
| `tokens` | `int` | The input and output tokens of all API calls of this answer. |
| `cost_usd` | `float` | The cost of these calls (the same values as `logs/calls.jsonl`). |
| `latency_ms` | `int` | The time of the `answer()` call. |

## Command line

```bash
uv run --locked ragdemo ask "I work in Belfast. How long is my rest break?" --region NI --version baseline
make ask QUESTION="I work in Belfast. How long is my rest break?" REGION=NI VERSION=baseline
```

Before the first answer of a version, make its index one time: `make chunk VERSION=<version>`, then `make index VERSION=<version>`. The index needs `OPENAI_API_KEY`, and the answer needs `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` in `.env`.
