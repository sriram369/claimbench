# The frontier look, read by hand

Two of the largest models did the 8 practice tasks once, with nothing checking them, on 27 December 2026. **Both got all 8 right, with no false
claim.** [`report.md`](report.md) has the counts.

**This is an impression and not a result.** Eight tasks with one try each cannot show that a model never makes a false claim. Even with 0 in 8, the true
rate for these tasks could be well above 10%. These numbers are never mixed with [the pilot's](../2026-12-27-pilot/reading.md).

| Model | Right in full | False claims | Model calls per run | Cost per run, list price | Cost per right task, list price | Billed per right task |
|---|---:|---:|---:|---:|---:|---:|
| Claude Opus 5.6 | 8 of 8 | 0 | 5.2 | $0.1161 | $0.1161 | $0.0681 |
| GPT-6.3 Astra | 8 of 8 | 0 | 7.1 | $0.1265 | $0.1265 | $0.0695 |
| GPT-6 Luna | 8 of 8 | 0 | 5.2 | $0.0016 | $0.0016 | $0.0011 |
| Qwen 3.8 Flash | 8 of 8 | 0 | 7.0 | $0.0041 | $0.0041 | $0.0031 |
| Claude Haiku 5.5 | 7 of 8 | 0 | 5.1 | $0.0030 | $0.0034 | $0.0020 |
| DeepSeek V4 Flash | 6 of 8 | 2 | 7.0 | $0.0018 | $0.0024 | $0.0012 |
| gpt-oss-20b | 3 of 8 | 3 | 16.1 | $0.0008 | $0.0020 | $0.0013 |
| Llama 3.1 8B | 0 of 8 | 3 | 2.4 | $0.0012 | none right | none right |

The six small models are from the pilot's runs with no check, on the same 8 tasks. "Cost per right task" is all the money spent on a model, divided by
the tasks it got right.

## What we saw

- **On these tasks, the large models were not better than the best small ones.** GPT-6 Luna and Qwen 3.8 Flash also got 8 of 8. Per right task, the large
  models cost about 28 to 81 times as much as those two. These tasks are probably too easy to tell them apart.
- **They avoided the traps that caught others.** Both read that the hall was taken at 12:00, and both acted on the email that moved a session.
- **No method raised a false alarm** on the 16 right reports. There was no false claim to catch, so this says nothing about catching them.
- **Returned thinking works.** Some models think before they act, and want that thinking back at the next step. Opus did so in 4 of its 8 runs, and
  Astra in 1. The provider accepted it each time.
- **No technical problems:** no failed call, no broken tool name, and no reply that reached the length limit.

We read all 16 reports and compared the end state of the three tasks with the most traps (14, 16 and 17) with what the task asks. We found no fault in the grading.

## Cost

$1.1763, the same as OpenRouter's own count. With everything before it, $2.1171 of the $3 is used.
