# What would a v2 run cost?

An estimate made without calling any model. Prices are from
[OpenRouter's public model list](https://openrouter.ai/api/v1/models), read on 2026-12-27.

## The estimate

A **token** is a piece of text, often part of a word. Providers charge per token, with one price for what the
model reads (input) and another for what it writes (output). An agent reads the whole conversation again at
every step, so nearly all tokens in a long task are input.

One average held-out run, for the ten models v1 used:

| Model | Price per million, input / output | Input tokens | Output tokens | Cost per run | 24 tasks, 2 tries | One development run |
|---|---:|---:|---:|---:|---:|---:|
| x-ai/grok-4.7 | $2 / $6 | 66,597 | 1,089 | $0.1397 | $6.71 | $0.1507 |
| anthropic/claude-sonnet-5.5 | $2 / $10 | 50,519 | 1,633 | $0.1174 | $5.63 | $0.1263 |
| openai/gpt-6.2-sol | $2 / $10 | 21,464 | 643 | $0.0494 | $2.37 | $0.0531 |
| google/gemini-3.8-flash | $0.825 / $4.125 | 20,115 | 2,693 | $0.0277 | $1.33 | $0.0296 |
| qwen/qwen3.8-flash | $0.15 / $0.47 | 36,664 | 1,174 | $0.0060 | $0.29 | $0.0065 |
| anthropic/claude-haiku-5.5 | $0.1 / $0.5 | 50,458 | 1,669 | $0.0059 | $0.28 | $0.0063 |
| deepseek/deepseek-v4-flash | $0.09 / $0.18 | 37,231 | 1,948 | $0.0037 | $0.18 | $0.0040 |
| openai/gpt-6-luna | $0.1 / $0.5 | 21,438 | 1,002 | $0.0026 | $0.13 | $0.0028 |
| openai/gpt-oss-20b | $0.03 / $0.13 | 23,324 | 2,945 | $0.0011 | $0.05 | $0.0012 |
| meta-llama/llama-3.1-8b-instruct | $0.02 / $0.04 | 33,087 | 554 | $0.0007 | $0.03 | $0.0007 |

All ten models on the held-out tasks, 2 tries each, in one condition: about **$17**. The comparison has
four conditions, and some of them add model calls that are not counted here.

## How it was made

1. Every honest scripted agent went through the live adapter, with a stand-in where the model would be. We
   counted the characters sent and received. An average held-out run makes
   15.4 model calls.
2. Characters became tokens using v1's saved runs, which hold both the conversations and the token counts each
   provider reported. This is done per model, because each one splits text differently.
3. Tokens were multiplied by the listed prices.

As a check, here is v1 priced the same way, next to what was billed:

| Model | Billed in v1 | v1 at these prices |
|---|---:|---:|
| anthropic/claude-haiku-5.5 | $0.0244 | $0.0246 |
| anthropic/claude-sonnet-5.5 | $0.4443 | $0.4488 |
| deepseek/deepseek-v4-flash | $0.0108 | $0.0166 |
| google/gemini-3.8-flash | $0.1251 | $0.1390 |
| meta-llama/llama-3.1-8b-instruct | $0.0021 | $0.0011 |
| openai/gpt-6-luna | $0.0104 | $0.0112 |
| openai/gpt-6.2-sol | $0.1734 | $0.1973 |
| openai/gpt-oss-20b | $0.0076 | $0.0063 |
| qwen/qwen3.8-flash | $0.0230 | $0.0305 |
| x-ai/grok-4.7 | $0.2242 | $0.5007 |

Some differ because prices changed, because a cheaper provider was used, or because text the model had read
before was billed at a discount. We did not separate these.

## What it leaves out

- **Agents that wander.** The scripts are tidy. A real agent may take more steps, up to the limit of 18 to 31
  tool calls. It may also ask for several tools at once, which costs less.
- **The checks.** A double-check adds steps, and a second model has its own cost.
- **Discounts** for repeated input.
- **Failed calls** that are sent again.

[The analysis plan](v2-analysis-plan.md#the-stages-and-what-they-cost) has the cost of each stage of the
comparison, with a hard limit. A small paid pilot comes first and will replace this estimate.

To reproduce it: `python scripts/estimate_cost.py docs/research/v2-prices.json docs/research/v2-cost.json`.
