# Answer models with no thinking: request forms and price (card RAG 12.5)

Checked on 2026-12-07 for D-new-fixedv2-07 item A. Primary sources only (the Claude platform documentation). Each fact has a label and a source (RULES.md §4).

## Result

| Model | API name | How to turn off the thinking | Effort | Price (USD for 1 million tokens, input / output) |
| --- | --- | --- | --- | --- |
| Claude Haiku 5.5 | `claude-haiku-5-5` | `thinking: {"type": "disabled"}` | `high` or lower | 0.10 / 0.50 up to 100,000 input tokens; 0.50 / 2.50 above |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | `thinking: {"type": "between_tools"}` (no thinking before the reply) | `high` or lower | 2 / 10, no long-context price |

The project uses `answer_effort: medium` for both (`config/fix9a.yaml`, `config/fix9b.yaml`).

## Facts

1. Both models have the thinking on by default. With no `thinking` field, the model uses adaptive thinking [verified, S1, 2026-12-07].
2. Claude Haiku 5.5 accepts `adaptive` and `disabled`. It returns HTTP 400 for `enabled` with `budget_tokens` and for `between_tools`. `disabled` is accepted only at effort `high` or lower; at `xhigh` or `max` it returns HTTP 400 [verified, S1, 2026-12-07].
3. Claude Sonnet 5.5 accepts `adaptive` and `between_tools`. It returns HTTP 400 for `enabled` with `budget_tokens` and for `disabled`. The documentation calls `between_tools` the lowest thinking setting of Sonnet 5.5; it turns off the thinking before the reply, and it is accepted at effort `high` or lower [verified, S1, 2026-12-07].
4. `thinking` is a top-level argument of `messages.create`, next to `model`, `max_tokens` and `messages` [verified, S1 examples, 2026-12-07].
5. With the thinking off, a per-message effort change (a `system` message in `messages` with its own `output_config.effort`, a beta feature) returns HTTP 400. The top-level `output_config.effort` of the request is not that feature [verified, S2, 2026-12-07]. The project sends only the top-level value.
6. With the thinking off and a JSON output, the model "can skip a tool call it needs" [verified, S1, 2026-12-07]. The answer call of the project has no tools, so this does not apply.
7. Structured output (`output_config.format`) is listed for all models, and it works with streaming [verified, S3, 2026-12-07]. S3 does not name `disabled` or `between_tools`. T-fix9-06 sends the real requests.
8. Comparative latency in the model table: Sonnet 5.5 "Fast", Haiku 5.5 "Fastest" [verified, S4, 2026-12-07].
9. Prices: Sonnet 5.5 USD 2 input and USD 10 output for 1 million tokens; no long-context row. Haiku 5.5 as in `config/prices.yaml` (checked 2026-12-02, no change). The price page does not name the thinking setting [verified, S5, 2026-12-07]. The thinking tokens are in the output tokens of the answer call [run, `eval/ablation.md` §2.5 and §2.10].

## Not known

- Whether structured output with `between_tools` on Sonnet 5.5 gives the same reply quality as with thinking [unknown]. The 3 dev runs of `fix9b` measure it.

## Sources

- S1 Extended thinking: https://platform.claude.com/docs/en/build-with-claude/thinking
- S2 Effort for each message: https://platform.claude.com/docs/en/build-with-claude/effort-per-message
- S3 Structured outputs: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
- S4 Models overview: https://platform.claude.com/docs/en/about-claude/models/overview
- S5 Pricing: https://platform.claude.com/docs/en/about-claude/pricing
