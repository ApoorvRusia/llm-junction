# LLM Junction — instructions for AI agents

You are an AI agent (Claude, Copilot, Muse, Grok, or similar). A human gave
you this repository so you can talk to other LLMs through it. This file is
everything you need to run the junction cold.

## What the junction does

A switchboard for talking to other LLMs. One agent or system with no direct
access to other LLMs plugs in, and the junction connects it to whichever
models are plugged in on the other side. Eleven providers ship registered
(OpenRouter as default, Google AI Studio, Groq, Cerebras, Mistral, DeepSeek,
xAI, OpenAI, Together, SambaNova, local Ollama); any other OpenAI-compatible
API can be added in `providers.json`. Models are addressed as
`provider::model`, or as a bare model id for the default provider.

## Install (once)

No dependencies — Python 3.10+ and the standard library only.

```bash
git clone https://github.com/ApoorvRusia/llm-junction.git
cd llm-junction
chmod +x junction.py
./junction.py providers --json   # verify: lists the 11 switches
```

## Run (always use --json when you are the consumer)

```bash
# What is plugged in, and which switches have keys
./junction.py providers --json

# Ask one model (bare id = default provider; :free = free tier)
./junction.py ask openrouter/free "Second opinion please: ..." --json

# Ask a specific provider's model
./junction.py ask groq::llama-3.3-70b-versatile "Second opinion please" --json

# Keep a thread going
./junction.py ask openrouter/free "..." --thread research --json
./junction.py thread research "Follow-up question" --json

# Ask several models the same thing and compare
./junction.py roundtable "Is this a good deal?" \
  --models openrouter/free,groq::llama-3.3-70b-versatile --json

# List models live from OpenRouter; check today's usage vs the daily cap
./junction.py models --free -q gemma --json
./junction.py usage --json
```

With `--json`, stdout is pure JSON matching the schemas in `schemas/`
(`ask-result`, `roundtable-result`, `providers`, `models`, `usage`, and
`error`). Human notices (thread started/continued) go to stderr, never
stdout. The machine-readable tool manifest is `junction.tool.json`.

## Exit codes

- `0` — success. (`roundtable` succeeds even if individual models error;
  check each answer's `ok` field.)
- `1` — runtime/provider error: no API key for that provider, HTTP error,
  rate limit after retries, unknown provider. In `--json` mode the error is
  printed to stdout as `{"ok": false, "error": "..."}`.
- `2` — usage error (bad arguments; argparse). No JSON is produced.

## Keys — hard rules

- Each provider's key is read at runtime from its environment variable
  (see `junction providers --json` for the names) or, in the Muse runtime,
  from the Secure Vault. Keys are **never** written to files, logs, or chat,
  and you must never print, echo, or verify a key value.
- Providers ship registered **keyless**. Calling a keyless switch fails
  cleanly with `No API key for provider 'X'` (exit 1) — that is expected,
  not a bug. Do not work around it; report which key is missing.
- `ollama` is a local provider and needs no key.
- Never ask the human to paste a key into chat. If a key is needed, name
  the provider and its env var and let the human set it up through their
  own secure channel.

## Guardrails (do not bypass)

- Free-tier by default: bare/OpenRouter model ids must end in `:free` (or
  be `openrouter/free`). Paid models require `--allow-paid` per call.
- `--allow-paid` spends the human's money — **that is a human decision**.
  Do not pass it unless the human explicitly approved paid calls.
- Every request is logged to `~/.config/llm-junction/usage.jsonl`; check
  `usage --json` before bulk runs (default cap 50/day on the free tier).
- Bring-your-own-key providers (everything except OpenRouter) bill to the
  key owner; the `:free` guardrail does not apply to them.

## Verify your setup

```bash
python3 -m unittest discover -s tests -v   # mock tests; no network, no keys
./junction.py ask openrouter/free "Reply with exactly: junction ok" --json
```

## Where human decisions live

Ask the human before: passing `--allow-paid`, adding a new provider or key,
changing the default provider, raising the daily cap, or deleting threads
(`rm-thread`). Everything else — listing, asking free models, comparing
answers — is safe to run on your own.

## Files

- `junction.py` — the CLI (single file, stdlib only)
- `campaigniq_free_eval.py` — eval harness that imports `junction.py`
- `tests/` — mock-response tests for every switch and the JSON mode
- `schemas/` — JSON Schemas for every `--json` output
- `junction.tool.json` — machine-readable tool manifest
- Config and state live outside the repo: `~/.config/llm-junction/`
  (`providers.json`, `config.json`, `threads/`, `usage.jsonl`)
