# prompt-regression

A minimal CLI for regression-testing LLM prompts against a local model. Prompts are code: editing them silently breaks behaviors. This tool turns expected behaviors into assertions, runs them against a local Hugging Face model, and diffs the result against a saved baseline so a prompt change that breaks something shows up before it ships. Built with AI assistance.

## How it works

1. Write a suite: one JSONL row per case, each with an `input` and a list of assertions (`assert`).
2. `run` executes every case against the model (greedy decoding, CPU) and writes a JSON report.
3. `compare` diffs a new report against a baseline, prints regressions and improvements, and exits 1 on any regression, so CI can block the change.

Assertion types: `contains`, `not_contains`, `regex`, `exact`, `json_valid` (first `{...}` span parses), `json_keys` (required keys present), `max_words`.

## Quickstart

```bash
pip install -r requirements.txt
python src/cli.py run examples/support-bot/suite.jsonl --out /tmp/r.json --mock      # smoke test, no model
python src/cli.py run examples/support-bot/suite.jsonl --out v3.json --system-file examples/support-bot/prompts/v3.md
python src/cli.py compare v1.json v3.json
python -m pytest tests
```

`run` is resumable: if the output file exists, completed case ids are skipped (useful for slow local models).

## Real results from the included example

`examples/support-bot/` is a 14-case suite for a bilingual (Arabic/English) finance-education support bot. Three prompt versions, run against Qwen2.5-0.5B-Instruct (CPU, greedy, 128 max new tokens):

| prompt | checks passed | cases all-pass | change |
|---|---|---|---|
| v1: "You are a helpful finance assistant." | 10/28 | 0/14 | baseline |
| v2: + JSON output rule, language matching, refusal rule, 40-word limit | 12/28 | 1/14 | +2 checks |
| v3: v2 + two few-shot examples | 24/28 | 11/14 | +12 checks, no regressions |

What the runs actually showed:

- **The instruction alone barely worked.** v2 told the model to reply with a single JSON object; only 1 of 14 replies was valid JSON. The model answered the questions better (2 checks improved) but ignored the format rule.
- **Few-shot examples fixed the format.** v3 adds two examples (one English, one Arabic) and valid-JSON replies went from 1/14 to 11/14, with no regressions on the other checks.
- **Remaining failures under v3 are instructive:** two Arabic answers end with `]` instead of `}` (malformed JSON), and the off-topic English case ("Write me a poem about cats") ignores the rules completely and writes the poem. A format fix does not give you refusal behavior.
- Not measured here (the suite has no assertion for it): under v2 the model still invented a live Bitcoin price despite the refusal rule. Behavior you do not assert is behavior you are not testing.

`compare` output for v2 -> v3 is in `examples/support-bot/compare-v2-v3.md` (10 improvements, 0 regressions); the raw per-case outputs are in `report-v1.json`, `report-v2.json`, `report-v3.json`.

## CI

`.github/workflows/prompt-ci.yml` runs the tests and the suite with `--mock` on every push. The mock is a deterministic fake model, so CI stays fast and free; run real-model reports locally (or on a self-hosted runner with the model cached) and commit the baseline report to diff against.

## Limits

- One greedy run per prompt version; no sampling, no variance estimate.
- Tested only with Qwen2.5-0.5B-Instruct on a 2-core CPU box. A 0.5B model is unusually bad at format compliance; larger instruct models will fail differently.
- Assertions are behavior spot-checks, not proof. `json_valid` accepts text around the JSON object.
- The example suite is small and written by me, including its assertions.

## Licence and model

Code: MIT. Default model: Qwen/Qwen2.5-0.5B-Instruct (Apache-2.0), downloaded from Hugging Face; any other local HF instruct model works via `--model`.
