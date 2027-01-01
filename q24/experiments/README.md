# Which draft branches earn a verification row?

I kept the R9 ranking. The [primary change](a8.patch) recovered 98 of the 428 missing choices at the original rejection positions. It moved the total from 428 to 425 when I counted new misses. On 33K Python, the small difference in decode speed changed sign across runs.

An eight-row tree has one anchor and seven proposals. I replayed 1,691 starts from 16 conversations with the same three candidate children per parent. A missing choice means the first rejection came at positions two through five, the needed token was among those three children, and no row had been assigned to it. A rescue only counts that first choice. The longer accepted prefixes gained 147 tokens, lost 90 elsewhere and finished 57 ahead. These starts overlap.

## Live comparisons

I tested both fixed histories and conversations with the generated answers carried forward. The [paired data](../comparison.json) covers 76 timing pairs from 124 timed launches. Some pairs share the same R9 control. I recorded the work separately in 40 instrumented launches. Every launch had a warmup and three complete greedy replies. Both arms matched on text, reasoning, request history, prompt length, completion length and prefix reuse. No launch reported memory pressure.

| Patch | What changed | Timed pairs | Workloads that passed out of eight |
|---|---|---:|---:|
| [a8](a8.patch) | Change the ranking when eight rows are available | 28 | 6 |
| [b8](b8.patch) | Give earlier children higher priority | 4 | 0 |
| [dual](dual.patch) | Combine a8 with [the sixteen-row rule](w16.patch) | 25 | 5 |
| [earlywide](earlywide.patch) | Combine b8 with the sixteen-row rule | 3 | 0 |
| [repriced](repriced.patch) | Keep the earlywide ranking and price rows with the original probabilities | 16 | 3 |

A workload needed at least three clean pairs, both launch orders, a repeatable decode gain, no sustained slowdown on follow-ups and no increase in target or draft work. An untested cell or a one-pair pilot cannot pass. The sixteen-row rule had a separate replay and ran inside the combined variants. For earlywide on fixed 33K Python I only measured work, so that case has no timing pair. The eight workloads cover two tasks, two lengths and two history modes. They do not estimate the frequency of each case in production.

For the four live-history tasks together, a8 saved 52 target calls, 1,213 target rows, 46 projection tiles, 55 draft calls and 416 draft rows on identical output. Pooling timed tokens over each task's median decode time gave 22.94 tokens/s for R9 and 23.22 for a8. The dual rule lost all three rolling Python pairs at 33K.

To inspect a variant, apply exactly one of these patches to a separate oMLX development tree after [r9.patch](../r9.patch). They each change the same three DFlash files. The recipe's source check will reject a modified installation. All six patches reconstruct the tested drafter, selector and kernel file digests on the pinned source.
