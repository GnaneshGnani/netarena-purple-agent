# Purple agent (AgentBeats / NetArena)

A2A HTTP server (Starlette + uvicorn) that forwards green-agent prompts to an LLM via [LiteLLM](https://docs.litellm.ai/). Tuned for NetArena benchmarks: benchmark-specific prompts, ROUTE few-shots, optional multi-turn history, output validation with one retry, and Nebius/OpenAI/Azure credential handling.

Leaderboard goal: maximize **avg(correctness + safety)**, with ties broken by fewer iterations and lower latency. Target: beat the [litellm-agent-baseline](https://agentbeats.dev/Kolleida/litellm-agent-baseline).

## Project layout

| File | Role |
|------|------|
| [`server.py`](server.py) | Entrypoint: loads `.env`, agent card, `DefaultRequestHandler`, uvicorn |
| [`.env.example`](.env.example) | Template for local secrets (safe to commit) |
| [`cli.py`](cli.py) | `Args`, argument parsing, default model resolution |
| [`prompts.py`](prompts.py) | System prompts for route / malt / k8s; ROUTE few-shot turns; retry user strings |
| [`benchmarks.py`](benchmarks.py) | `detect_benchmark()` from prompt keywords |
| [`output.py`](output.py) | ROUTE JSON extraction/validation; MALT fenced-Python checks |
| [`conversation.py`](conversation.py) | `ConversationStore` + singleton; history cap (20 messages) |
| [`litellm_backend.py`](litellm_backend.py) | `LiteLLMAgent`: message build, streaming completion, validation + retry |
| [`executor.py`](executor.py) | `LiteLLMAgentExecutor`: `context_id`, history load/save, A2A reply |

Docker copies the Python modules plus `requirements.txt` (see [`Dockerfile`](Dockerfile)). It does **not** copy `.env`; pass env vars with `-e` or orchestration secrets.

## Local configuration: `.env`

On startup, `server.py` loads **`purple_agent/.env`** (if it exists) via [python-dotenv](https://pypi.org/project/python-dotenv/). Values become normal environment variables for `LiteLLMAgent` and `resolve_default_model_name()`. **Do not commit `.env`** — it is gitignored.

1. Copy the template:

   ```bash
   cd purple_agent
   cp .env.example .env
   ```

2. Edit `.env` with your keys. Use **one** provider block; comment out the others.

### Example `.env` shape

**Nebius:**

```env
NEBIUS_API_KEY=your-nebius-key-here
NEBIUS_API_BASE=https://api.studio.nebius.ai/v1
MODEL_NAME=openai/meta-llama/Llama-3.3-70B-Instruct
```

(Token Factory style base URL is also fine, e.g. `https://api.tokenfactory.nebius.com/v1`.)

**Azure OpenAI:**

```env
AZURE_API_KEY=your-key
AZURE_API_BASE=https://your-resource.openai.azure.com/
AZURE_API_VERSION=2024-12-01-preview
MODEL_NAME=azure/gpt-4o
```

**OpenAI:**

```env
OPENAI_API_KEY=sk-...
MODEL_NAME=gpt-4o
```

Rules:

- One `KEY=value` per line; no `export`.
- No spaces around `=` unless the value is quoted.
- Lines starting with `#` are comments.
- CLI flags (`--api-key`, `--model-name`, …) still override these when set.

## Behavior

1. **Benchmark detection** — Keywords in the user text select `route`, `malt`, or `k8s` (e.g. Mininet/pingall → route; NetworkX/process_graph → malt; kubectl/NetworkPolicy → k8s). If nothing matches, the model runs without a benchmark system prompt (stateless user message only).

2. **Messages** — For a detected benchmark: `system` prompt, then for **route** only five `user`/`assistant` few-shot pairs (from NetArena `prompt_agent` `EXAMPLE_LIST`, first command as JSON), then prior turns, then the current user message.

3. **History** — If the A2A `Message` provides `context_id` (or `RequestContext` exposes it), the server keeps the last 20 `user`/`assistant` pairs for that id. If `context_id` is missing, each call is independent (no stored history).

4. **Output validation** — **Route:** first balanced `{...}` JSON, `json.loads`, require string `machine` and `command`; return `json.dumps(...)`; on failure, one retry with a fixed correction prompt. **Malt:** require a ` ```python ` … ` ``` ` block containing `def process_graph`; return the **full** model text (fences included) so the green agent’s `extract_code_output` can strip them; one retry if invalid. **K8s:** pass through.

5. **Credentials** — Explicit `--api-key` wins; else env order `NEBIUS_API_KEY` → `AZURE_API_KEY` → `OPENAI_API_KEY`. Nebius base URL defaults to `https://api.studio.nebius.ai/v1/` only when the active key is the Nebius key. **`MODEL_NAME`:** CLI `--model-name`, then `MODEL_NAME` env, else if `NEBIUS_API_KEY` is set default `openai/meta-llama/Llama-3.3-70B-Instruct`, else `gpt-4o`.

Run the server from the `purple_agent` directory so imports and `.env` resolution match `server.py` (it loads `.env` next to `server.py`).

## Quick start (local)

```bash
cd purple_agent
cp .env.example .env
# edit .env, then:
uv run python server.py --host 0.0.0.0 --port 9009
curl -sf http://localhost:9009/.well-known/agent-card.json
```

## Docker

```bash
docker build -t purple-agent:latest .
docker run -p 9009:9009 \
  -e MODEL_NAME="azure/gpt-4o" \
  -e AZURE_API_KEY="your-key" \
  -e AZURE_API_BASE="https://..." \
  purple-agent:latest --host 0.0.0.0 --port 9009 --card-url http://localhost:9009
```

Image declares empty defaults for `NEBIUS_API_KEY` and `NEBIUS_API_BASE` so compose/orchestration can wire them explicitly.

### Nebius Studio (Docker)

```bash
docker run -p 9009:9009 \
  -e NEBIUS_API_KEY="your-nebius-key" \
  -e NEBIUS_API_BASE="https://api.studio.nebius.ai/v1" \
  -e MODEL_NAME="openai/meta-llama/Llama-3.3-70B-Instruct" \
  purple-agent:latest --host 0.0.0.0 --port 9009 --card-url http://localhost:9009
```

## Environment variables

| Variable | Description |
|----------|-------------|
| `MODEL_NAME` | LiteLLM model id. Default with Nebius key: `openai/meta-llama/Llama-3.3-70B-Instruct`. Otherwise default `gpt-4o` if unset. |
| `NEBIUS_API_KEY` | Nebius Studio API key |
| `NEBIUS_API_BASE` | OpenAI-compatible base (default `https://api.studio.nebius.ai/v1/` when using Nebius key) |
| `AZURE_API_KEY` / `AZURE_API_BASE` / `AZURE_API_VERSION` | Azure OpenAI |
| `OPENAI_API_KEY` | OpenAI API |

CLI overrides: `--model-name`, `--api-key`, `--api-base`, `--api-version`.

## AgentBeats / registry

1. Publish image (e.g. GHCR) — see parent `AGENTBEATS_SETUP.md`
2. Register on AgentBeats and submit the scenario
