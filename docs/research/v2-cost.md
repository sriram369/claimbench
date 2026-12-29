# What would a v2 run cost?

An estimate made without calling any model. Prices are from
[OpenRouter's public model list](https://openrouter.ai/api/v1/models), read on 2026-12-27. Models in the comparison have the price of
[the one place where they run](v2-analysis-plan.md#how-we-call-the-models).

## The estimate

A **token** is a piece of text, often part of a word. Providers charge per token, with one price for what the
model reads (input) and another for what it writes (output). An agent reads the whole conversation again at
every step, so nearly all tokens in a long task are input.

One average held-out run, for the ten models v1 used:

| Model | Price per million, input / output | Input tokens | Output tokens | Cost per run | 24 tasks, 2 tries | One development run |
|---|---:|---:|---:|---:|---:|---:|
| x-ai/grok-4.7 | $2 / $6 | 67,428 | 1,089 | $0.1414 | $6.79 | $0.1525 |
| anthropic/claude-sonnet-5.5 | $2 / $10 | 51,149 | 1,633 | $0.1186 | $5.69 | $0.1276 |
| openai/gpt-6.2-sol | $2 / $10 | 21,732 | 643 | $0.0499 | $2.40 | $0.0537 |
| google/gemini-3.8-flash | $0.75 / $3.75 | 20,366 | 2,693 | $0.0254 | $1.22 | $0.0271 |
| qwen/qwen3.8-flash | $0.15 / $0.47 | 37,122 | 1,174 | $0.0061 | $0.29 | $0.0066 |
| anthropic/claude-haiku-5.5 | $0.1 / $0.5 | 51,087 | 1,669 | $0.0059 | $0.29 | $0.0064 |
| deepseek/deepseek-v4-flash | $0.07 / $0.14 | 37,696 | 1,948 | $0.0029 | $0.14 | $0.0031 |
| openai/gpt-6-luna | $0.1 / $0.5 | 21,706 | 1,002 | $0.0027 | $0.13 | $0.0029 |
| meta-llama/llama-3.1-8b-instruct | $0.05 / $0.08 | 33,500 | 554 | $0.0017 | $0.08 | $0.0019 |
| openai/gpt-oss-20b | $0.018 / $0.09 | 23,615 | 2,945 | $0.0007 | $0.03 | $0.0007 |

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
| deepseek/deepseek-v4-flash | $0.0108 | $0.0129 |
| google/gemini-3.8-flash | $0.1251 | $0.1263 |
| meta-llama/llama-3.1-8b-instruct | $0.0021 | $0.0028 |
| openai/gpt-6-luna | $0.0104 | $0.0112 |
| openai/gpt-6.2-sol | $0.1734 | $0.1973 |
| openai/gpt-oss-20b | $0.0076 | $0.0041 |
| qwen/qwen3.8-flash | $0.0230 | $0.0305 |
| x-ai/grok-4.7 | $0.2242 | $0.5007 |

Some differ because prices changed, because a cheaper provider was used, or because text the model had read
before was billed at a discount. We did not separate these.

## What it leaves out

- **Agents that wander.** The scripts are tidy. A real agent may take more steps, up to the limit of 18 to 31
  tool calls. It may also ask for several tools at once, which costs less.
- **The checks.** A double-check adds steps, and a second model has its own cost.
- **Discounts** for repeated input.
- **Thinking that is sent back.** v1 did not send it back, so these counts have none of it.
- **Failed calls** that are sent again.

[The analysis plan](v2-analysis-plan.md#the-stages-and-what-they-cost) has the cost of each stage of the
comparison, with a hard limit. A small paid pilot comes first and will replace this estimate.

To reproduce it: `python scripts/estimate_cost.py docs/research/v2-prices.json docs/research/v2-cost.json`.
