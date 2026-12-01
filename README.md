<h1 align="center">
  <a href="https://apoorvrusia.github.io/llm-junction/"><img src="docs/assets/logo.webp" alt="LLM Junction" width="72" valign="middle" /></a> LLM Junction
</h1>

<p align="center">
  <img src="https://img.shields.io/badge/providers-11%20registered-08C?style=flat" alt="11 providers registered" />
  <img src="https://img.shields.io/badge/models-300%2B%20via%20OpenRouter-08C?style=flat" alt="300+ models via OpenRouter" />
  <img src="https://img.shields.io/badge/Python-stdlib%20only-08C?style=flat" alt="Python, standard library only" />
</p>

<h2 align="center">A switchboard for talking to other LLMs.</h2>

<p align="center">
  One agent plugs in. Every model you have is on the other side. Eleven provider switches ship registered and keyless — a provider only needs its API key at call time, so the whole board can be wired before any account exists.
</p>

<h3 align="center"><a href="https://apoorvrusia.github.io/llm-junction/"><ins>See it live</ins></a> &nbsp;·&nbsp; <a href="https://apoorvrusia.github.io/llm-junction/demo.mp4"><ins>Watch the 62-second demo →</ins></a></h3>

<p align="center">
  <a href="https://apoorvrusia.github.io/llm-junction/demo.mp4"><img src="docs/demo-poster.jpg" alt="LLM Junction demo: the switchboard, one-command usage, agent-first mode, and the CampaignIQ run" width="860" /></a>
</p>

## Features

<table>
<tr>
<td width="50%" valign="middle">

### Eleven switches, wired keyless

OpenRouter (300+ models through a single key) first, plus Google AI Studio, Groq, Cerebras, Mistral, DeepSeek, xAI, OpenAI, Together, SambaNova, and local Ollama (no key). Any OpenAI-compatible API can be added and addressed as `provider::model`.

[Built-in switches ↓](#built-in-switches)

</td>
<td width="50%">
  <a href="https://apoorvrusia.github.io/llm-junction/demo.mp4"><img src="docs/demo-poster.jpg" alt="LLM Junction demo poster" width="100%" /></a>
</td>
</tr>
<tr>
<td width="50%" valign="middle">

### Agent-first by design

`--json` output, exit codes `0/1/2`, a machine-readable tool manifest, JSON Schemas, and an `AGENTS.md` — an agent with no direct LLM access can route calls through the junction and gate on the results.

[For agents ↓](#for-agents)

</td>
<td width="50%">
  <img src="docs/assets/logo.webp" alt="LLM Junction mark: one source node fanning out through a junction to three model nodes" width="100%" />
</td>
</tr>
</table>

**Also in the box:**

- **One-command usage** — `junction.py ask provider::model "prompt"` and you're talking to another model.
- **Free-tier friendly** — Groq, Cerebras, Mistral, and SambaNova all have free tiers; keys plug in per provider when you're ready.
- **Proven in production** — ran the 7-model CampaignIQ evaluation (280 answers scored under one rubric).

---

## The idea

One agent or system that has no direct access to other LLMs plugs
into the junction, and the junction connects it to whichever models are
plugged in on the other side. Providers are pluggable — eleven switches ship
registered (OpenRouter first, 300+ models through a single key), and any
other OpenAI-compatible API can be added and is then addressable as
`provider::model`. Switches ship keyless: a provider only needs its API key
at call time, so the whole board can be wired before any account exists.

## How it works

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'lineColor': '#22d3ee', 'fontSize': '15px'}}}%%
flowchart TD
    A["Agent or system<br/><i>no direct access to other LLMs</i>"]:::agent --> B["<b>LLM Junction</b><br/>junction CLI"]:::core
    B --> C["Provider registry<br/><i>providers.json</i>"]:::core
    C --> D["OpenRouter<br/>300+ models"]:::prov
    C --> E["xAI · OpenAI<br/>Grok · GPT"]:::prov
    C --> F["Google AI Studio<br/>Gemini · Gemma"]:::prov
    C --> G["Groq · Cerebras · SambaNova<br/>fast lanes"]:::prov
    C --> L["Mistral · DeepSeek · Together<br/>open models"]:::prov
    C --> M["Ollama<br/>local, no key"]:::prov
    D --> H["Gemma · Llama · Qwen<br/>Mistral · Nemotron · ..."]:::models
    H --> I["Answers flow back<br/>to the agent"]:::agent
    E --> I
    F --> I
    G --> I
    L --> I
    M --> I
    B -.-> J["Guardrails<br/>free-tier by default<br/>paid needs --allow-paid"]:::side
    B -.-> K["Threads & usage log<br/><i>~/.config/llm-junction/</i>"]:::side

    classDef agent fill:#0a1628,stroke:#22d3ee,stroke-width:2px,color:#e6f7ff
    classDef core fill:#083344,stroke:#22d3ee,stroke-width:2px,color:#ffffff
    classDef prov fill:#0e2a3f,stroke:#38bdf8,stroke-width:1.5px,color:#e6f7ff
    classDef models fill:#123a5c,stroke:#7dd3fc,stroke-width:1.5px,color:#e6f7ff
    classDef side fill:#1e293b,stroke:#f59e0b,stroke-width:1.5px,color:#fef3c7
```

## Setup

No dependencies — Python 3.10+ and the standard library only.

```bash
export OPENROUTER_API_KEY="sk-or-v1-..."   # get one at openrouter.ai/keys
chmod +x junction.py
./junction.py providers
```

## Usage

```bash
# what is plugged in
junction providers

# list models (live from OpenRouter)
junction models --free -q gemma

# ask one model (bare id = default provider)
junction ask google/gemma-3-27b-it:free "Explain covered calls like I'm five"

# let OpenRouter pick an available free model
junction ask openrouter/free "Give me a second opinion on this idea"

# keep a thread going
junction ask openrouter/free "Second opinion please: ..." --thread research
junction thread research "What about the downside risk?"

# ask several models the same thing, compare answers
junction roundtable "Is this a good deal?" \
  --models google/gemma-3-27b-it:free,meta-llama/llama-3.3-70b-instruct:free

# threads and usage
junction threads
junction show research
junction usage
```

## For agents

Junction is agent-first. Every command supports `--json` for machine-readable
output, with a stable exit-code contract and JSON Schemas you can validate
against.

- **Agent instructions:** [`AGENTS.md`](AGENTS.md) — cold-start runbook for an
  AI agent using the junction (install, commands, guardrails, human gates).
- **Tool manifest:** [`junction.tool.json`](junction.tool.json) — every
  command, its invocation, output schema, and side effects.
- **Schemas:** [`schemas/`](schemas/) — JSON Schema for each `--json` output
  (`ask-result`, `roundtable-result`, `providers`, `models`, `usage`,
  `error`).
- **Exit codes:** `0` success · `1` runtime/provider error (in `--json` mode,
  stdout is `{"ok": false, "error": "..."}`) · `2` usage error (no JSON).
- With `--json`, stdout is pure JSON; human notices go to stderr.

```bash
./junction.py providers --json
./junction.py ask openrouter/free "Second opinion please: ..." --json
./junction.py roundtable "Is this a good deal?" \
  --models openrouter/free,groq::llama-3.3-70b-versatile --json
```

Human output is unchanged without `--json`.

## Built-in switches

Eleven providers ship registered in the default registry. Each needs only
its API key at call time (environment variable, or a Secure Vault connection
in the Muse runtime) — until then it fails with a clear "No API key"
message. Ollama is local and needs no key at all.

| Provider | Base URL | Key env var | Notes |
|---|---|---|---|
| `openrouter` (default) | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | 300+ models; `:free` tier |
| `google-aistudio` | `https://generativelanguage.googleapis.com/v1beta/openai` | `GOOGLE_AISTUDIO_API_KEY` | Gemini/Gemma on your own quota |
| `groq` | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | Fast open-model inference; free tier |
| `cerebras` | `https://api.cerebras.ai/v1` | `CEREBRAS_API_KEY` | Very fast inference; free tier |
| `mistral` | `https://api.mistral.ai/v1` | `MISTRAL_API_KEY` | Mistral models; free mode |
| `deepseek` | `https://api.deepseek.com/v1` | `DEEPSEEK_API_KEY` | DeepSeek models; cheap PAYG |
| `xai` | `https://api.x.ai/v1` | `XAI_API_KEY` | Grok models |
| `openai` | `https://api.openai.com/v1` | `OPENAI_API_KEY` | GPT models |
| `together` | `https://api.together.xyz/v1` | `TOGETHER_API_KEY` | Open models, PAYG |
| `sambanova` | `https://api.sambanova.ai/v1` | `SAMBANOVA_API_KEY` | Fast open-model inference; free tier |
| `ollama` | `http://localhost:11434/v1` | — | Local models; no key needed |

```bash
export GROQ_API_KEY="..."
junction ask groq::llama-3.3-70b-versatile "Second opinion please"
junction ask ollama::llama3.1 "Local second opinion"   # local: no key at all
```

## Plugging in another provider

Any OpenAI-compatible chat-completions API works. Add it to
`~/.config/llm-junction/providers.json` (entries there override the
built-in defaults):

```json
{
  "default": "openrouter",
  "providers": {
    "myprovider": {
      "base_url": "https://api.example.com/v1",
      "key_env": "MYPROVIDER_API_KEY"
    }
  }
}
```

Then address its models directly:

```bash
export MYPROVIDER_API_KEY="..."
junction ask myprovider::some-model "Second opinion please" --allow-paid
```

A provider that needs no credential (a local server) can set
`"auth": "none"`; if its key env var is set anyway, the key is still sent.

## Tests

Mock-response tests cover every registered switch — request URL, auth
header, payload, response parsing, the keyless error path, and the local
no-auth path. No network, no real keys:

```bash
python3 -m unittest discover -s tests -v
```

## Free tier (OpenRouter)

OpenRouter's free tier needs no credit card. Models whose IDs end in `:free`
cost nothing: **20 requests/min, 50/day** (rises to 1,000/day after a one-time
$10 credit purchase — you never have to spend it). `openrouter/free` routes to
whichever free model is currently available.

The free bench is open-weight models (Gemma, Llama, Qwen, Mistral, …) and the
lineup churns — list live with `junction models --free` rather than pinning
one forever.

## Guardrails

- Paid models are refused by default. `--allow-paid` opts in per call.
- `usage` shows today's request count against the daily cap (default 50,
  configurable in `~/.config/llm-junction/config.json`).
- Threads persist under `~/.config/llm-junction/threads/`.
- Each provider's key is read from its configured environment variable at
  runtime and never written to disk, logs, or chat.

## How it was used: CampaignIQ

[CampaignIQ](https://apoorvrusia.github.io/campaigniq-eval-set/) asked whether
LLMs can be trusted with marketing analytics questions — 40 hallucination-trap
questions, each engineered to tempt one specific failure. The same 40 questions
had to go to 7 different models, with fresh context per question: 280 answers
in total. Junction was the switchboard that made that one runner instead of
seven integrations:

- **One interface for every model.** Each model was addressed the same way —
  bare id or `provider::model` — so the eval runner (`campaigniq_free_eval.py`
  in this repo) never cared which API sat behind a model.
- **Fresh context per question.** Every case ran as its own request, so no
  answer could leak into the next — the fairness rule the whole eval depended on.
- **The free bench did the work.** The full run rode the free tier, so
  cost-vs-quality could be compared across open-weight models before spending
  anything on flagships.

The scores and methodology live in the CampaignIQ repo (the cheapest model
won, 73/80) — they are deliberately not duplicated here. CampaignIQ is one use
case that rode on the junction; the switchboard itself is general.

## Why it exists

Built to give an AI assistant a "phone a friend" line to other models —
second opinions in chat, multi-model eval harnesses, and cost-vs-quality
comparisons across the free bench before spending on flagships.
