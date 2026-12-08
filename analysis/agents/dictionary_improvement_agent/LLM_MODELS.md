# LLM models for the dictionary-improvement agent

Prices are **USD per 1M tokens (MTok)** for standard API (not Batch). Sources: [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing), [Claude models](https://platform.claude.com/docs/en/models/overview), [OpenAI pricing](https://developers.openai.com/api/docs/pricing) (checked 2026-12-03).

Pass a model with `--llm-model ID` and `--provider anthropic|openai`.

**Currently used in our runs:** `claude-haiku-4-5-20251001` (Anthropic).  
**Code default if you omit `--llm-model`:** `claude-sonnet-4-5-20250929` (Anthropic) or `gpt-4.1` (OpenAI).

## Capability vs price (agent-relevant)

Rough “power” for tool-using agent loops: planning quality, tool discipline, resistance to premature `finish`. Higher is stronger (subjective).

### Anthropic (recommended for this agent)

| Power | Model | API ID (examples) | Input $/MTok | Output $/MTok | Notes |
|---:|---|---|---:|---:|---|
| 5 | Claude Fable 5.2 | `claude-fable-5-2` | 8.00 | 40.00 | Strongest long-horizon agentic / reasoning |
| 4 | Claude Opus 5.5 | `claude-opus-5-5` | 4.00 | 20.00 | Flagship agentic coding / knowledge work |
| 3 | Claude Sonnet 5.5 | `claude-sonnet-5-5` | 2.00 | 10.00 | Best speed/intelligence balance (current Sonnet) |
| 3 | Claude Sonnet 5 | `claude-sonnet-5` | 2.00 | 10.00 | Same list price as 5.5 |
| 2 | Claude Haiku 5.5 | `claude-haiku-5-5` | 0.10† | 0.50† | Fast / cheap; †≤100K prompt (else $0.50 / $2.50) |
| 2 | **Claude Haiku 4.5** *(our runs)* | `claude-haiku-4-5-20251001` | **1.00** | **5.00** | What we have been using |
| 3* | Claude Sonnet 4.5 | `claude-sonnet-4-5-20250929` | 3.00 | 15.00 | Code default; **retired** on Claude API (still on some Bedrock paths) |
| 4* | Claude Opus 4.5 | `claude-opus-4-5-*` | 5.00 | 25.00 | Prior Opus gen (200K context) |

\* Older generation still callable if your account has the snapshot.

### OpenAI (`--provider openai`)

| Power | Model | API ID | Input $/MTok | Output $/MTok | Notes |
|---:|---|---|---:|---:|---|
| 4 | GPT-5.4 | `gpt-5.4` | 2.50 | 15.00 | Strong current mid/high tier |
| 3 | GPT-5 | `gpt-5` | 1.25 | 10.00 | Reasoning / agentic (older flagship) |
| 3 | GPT-4.1 | `gpt-4.1` | 2.00 | 8.00 | Adapter default; good tool calling |
| 2 | GPT-5-mini | `gpt-5-mini` | 0.25 | 2.00 | Cheaper / lighter |
| 2 | GPT-4.1-mini | `gpt-4.1-mini` | 0.40 | 1.60 | Cheaper / lighter |
| 1 | GPT-5-nano / 4o-mini | `gpt-5-nano`, `gpt-4o-mini` | 0.05–0.15 | 0.40–0.60 | Fastest/cheapest; weak for this agent |

## Cost snapshot (relative)

For a typical agent step that is ~heavy on **input** (system + tools + history) and modest **output**:

| Choice | ≈ cost vs Haiku 4.5 (in/out) |
|---|---|
| Haiku 4.5 *(current)* | 1× / 1× ($1 / $5) |
| Haiku 5.5 (≤100K) | ~0.1× / 0.1× |
| Sonnet 5.5 | 2× / 2× |
| Opus 5.5 | 4× / 4× |
| Fable 5.2 | 8× / 8× |
| GPT-4.1 | 2× / 1.6× |

## Practical picks for this repo

| Goal | Suggestion |
|---|---|
| Cheap smoke / many steps | `claude-haiku-5-5` or keep `claude-haiku-4-5-20251001` |
| Default quality/cost | `claude-sonnet-5-5` |
| Harder Pareto / tool strategy | `claude-opus-5-5` |
| Max reasoning budget | `claude-fable-5-2` |

Example:

```bash
python -m analysis.agents.dictionary_improvement_agent run \
  --provider anthropic \
  --llm-model claude-sonnet-5-5 \
  ...
```
