# Muse Glimmer 1.5 30B on a 24 GB Mac

I ran one conversation with two follow-ups on a virtual Apple M6 with 24 GiB. I got up to **33.84 tokens/s on Python** and **18.48 on prose** with short prompts. At 33K input tokens, Python still decoded at 30.30 tokens/s in the median run. The first token took almost seven minutes. Reusing a prefix makes the biggest difference to the wait.

The [Q24 target](https://huggingface.co/Avifenesh/Muse-Glimmer-1.5-30B-oQ4e-24GB-MLX) includes vision and takes 16.97 GB. It uses 4-bit affine language weights in groups of 64 and 4-bit vision weights in groups of 32. The [DFlash2 assistant](https://huggingface.co/Avifenesh/Muse-Glimmer-1.5-30B-INT4-assistant-MLX-g128) uses groups of 128. Q24 names the memory budget. The [larger Mac recipe](../README.md) has different weights and cache files.

The G128 file has 36 packed projection weights, 11 BF16 projection weights and two BF16 selector codebooks. I pinned the oMLX fallback for unquantized assistants at 4 bits in groups of 64. The [loader](https://github.com/jundot/omlx/blob/7c75ca6aca7a6b1f3b6abefaa29e199a911f692e/omlx/speculative/dflash/__init__.py#L377-L393) skips that conversion for this already quantized checkpoint.

## Run it

Use Apple Silicon, macOS 15 or later, Git, [uv](https://docs.astral.sh/uv/getting-started/installation/) and a local SSD. Allow about 19 GB for the model downloads, plus the Python environment and prefix cache. I used a dedicated M6 guest with macOS 26.6.2, MLX 0.33.0 and a 20,480 MiB wired memory limit. The scripts leave the system limit alone. Hardware, macOS and other applications affect how much context fits.

```sh
git clone https://github.com/avifenesh/glimmer15-mac-recipe.git
cd glimmer15-mac-recipe
./q24/install.sh
./q24/serve.sh --ssd-gib 25
```

Open a second terminal in the repo. The first check reads a number, asks for the last three digits and asks for the original number again. It sends each full answer back with the next question.

```sh
~/glimmer15-q24/venv/bin/python q24/check.py
~/glimmer15-q24/venv/bin/python q24/check.py --long-input
```

The OpenAI-compatible endpoint is `http://127.0.0.1:8026/v1`. Use model `glimmer15`. Pass `--port` to the launcher and client to change the port. Set `ROOT` to an empty directory before installing to change the default `~/glimmer15-q24`. Use that same value when serving and the Python interpreter under that directory for checks. The launcher verifies the engine and both sets of weights on every start, refreshes the recipe settings and allows one server per installation. Without `--ssd-gib`, oMLX sizes the SSD cache automatically.

For the measured greedy path, send `temperature: 0` and set `reasoning_effort` to `low` in both the request and `chat_template_kwargs`. The [client](check.py) fixes the template date to keep the prefix stable. The default settings use temperature 1, top-p 0.95 and top-k 64. The server processes one request at a time. For video and queued requests try `~/glimmer15-q24/venv/bin/python check_video.py 8026` and `~/glimmer15-q24/venv/bin/python check_batch.py 8026`.

Video tokens count toward the prompt limit. oMLX uses both the clip and the frame preprocessing settings to identify a cached prefix. It rejects the clip if it cannot seek to a requested frame. It ignores the soundtrack. Send video with text in its own request, separate from still images or audio.

I ran the release checks separately from the benchmarks. R9 and the long build each passed three text turns, a solid blue image, a video in both frame orders, a video cache replay and six queued requests at temperatures 0 and 1. Both rejected the malformed MP4 with HTTP 400. R9 crossed the engine's soft memory threshold during video and returned to normal. The long build stayed below the threshold. macOS memory pressure stayed normal at the checks.

## Three-turn conversations

Each run starts a fresh server with an empty prefix cache, warms up once, then streams three complete replies at low reasoning effort. I sent the model's own previous replies, including reasoning. I set no client token cap. Decode divides the sum of completion tokens minus one per turn by time after the first text or reasoning event in each turn. Follow-ups pool only turns two and three. Wall time includes prefill and all three replies. Each column except the best rate gives the median across launches.

| Task | First input | Runs | Best tok/s | Decode tok/s | Follow-ups tok/s | First wait, s | Wall, s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Python | 181 | 3 | 33.84 | 33.74 | 33.08 | 4.31 | 143.38 |
| Prose | 162 | 3 | 18.48 | 18.47 | 18.72 | 4.64 | 195.57 |
| Python | 33,081 | 5 | 30.33 | 30.30 | 29.49 | 410.64 | 560.33 |
| Prose | 33,062 | 3 | 15.92 | 15.92 | 16.30 | 410.75 | 655.71 |

[Measurements](measurements.json) include all 28 R9 controls from the primary allocation test. Fourteen used live history as above. The other fourteen replayed saved answers. The short tasks are an LRU implementation and a debate about the Roman Republic. For the longer runs I prepended 144,000 characters of repeated prose. Those two tasks measure the effect of length on this setup. They say little about accuracy on long documents.

```sh
~/glimmer15-q24/venv/bin/python q24/bench.py python
~/glimmer15-q24/venv/bin/python q24/bench.py prose
~/glimmer15-q24/venv/bin/python q24/bench.py python --context document.txt
```

The [benchmark](bench.py) runs the same rolling prompts and prints per-turn timing and usage. Supply your own UTF-8 text to exercise the longer shape. Its token count will vary. A running server may already have a cached prefix. Check the returned cache counts before comparing first waits.

## Long sessions

```sh
# Stop the first server before switching.
./q24/install.sh --long
./q24/serve.sh --long --ssd-gib 25
```

This build shares the weights and has a separate SSD cache. It checks whether the Metal pool has at least 512 MiB free after the target layout changes. When the memory guard permits, the scheduler releases that scratch space at its next synchronization point.

oMLX checks the **prompt** against 262,144 tokens. That includes history, tool schemas and image tokens. It handles output separately, with a default ceiling of 1,048,576. Leave room for reasoning, replies and the next question. At 260,353 input tokens, only 1,791 more tokens fit within the tested budget. Set `max_tokens` on requests near the limit if you need to stay inside that budget.

With 129,024 tokens cached, one three-turn run per task reached 22.84 tokens/s on Python and 13.20 on prose around 130K. At about 243K with a warm cache, one run per task reached 13.42 and 11.31. I used these runs to check that the model fit.

At **260,353 input tokens** the cold server answered all three recall questions. It took 4,692 seconds to the first token and failed the prefix reuse check. With 14.31 GiB free at launch, the effective SSD budget fell below the chain size. After recovering the cached pages, a new server reused 260,351 tokens and passed all three questions. Allow about 11.44 GiB for that prefix and up to another 9.69 GiB for temporary snapshots, plus room for swap and replies.

### Short follow-ups near 260K

```sh
./q24/install.sh --standard
./q24/serve.sh --standard --ssd-gib 25
```

This third build keeps target weights in their standard MLX layout between turns. It retains the ordered verifier and the packed assistant. It has its own prefix cache. The first request on a new installation still needs prefill.

I compared the two layouts on a recall task with 260,351 cached tokens, then reversed the order. Three replies took 76.90 and 115.21 seconds with the standard layout, compared with 117.46 and 159.56 seconds with the packed layout. All four runs matched on replies and verification cycles. Each run crossed the soft memory threshold. I would use this option for short recall replies near the context limit. Two pairs under pressure cannot establish a general speed advantage.

## What greedy verification matched

I compared R9 with the same ordered verifier limited to one token at a time, with the assistant loaded and prompt copies disabled. All 4,513 Python and 3,742 prose token choices matched over six short fixed-history turns. A separate unassisted oMLX run with the assistant unloaded gave different complete replies on all six requests. Matrix shapes and reduction order can affect near ties. The allocation comparisons below use R9 as the reference.

## Why I kept R9

The greedy path on the tested M6 uses reversible layouts for the target and draft projections. It charges for another projection tile at row nine and accounts for extra attention work as the context grows. The draft automatically selects a smaller vocabulary when eligible. Q24 scores all 202,048 tokens. The model files stay unchanged. [Model settings](model_settings.json) enable the 8-bit affine KV cache, 1,024-token draft window and on-demand vision encoder. The scheduler starts with 2,048-token prefill chunks and can shrink them under pressure.

I tried changing which branches get eight verification rows. Across 1,691 matched starts, the change rescued 98 of 428 first rejections caused by missing rows at positions two through five. It gained 147 accepted proposals and lost 90 elsewhere. The live change passed six of eight workload checks. At 33K on Python, the median rate moved by +0.44% with live history and -0.52% with fixed history. Neither result held across all five pairs. R9 remains the default. The timing comparisons used matching outputs including reasoning. A different engine or hardware can change greedy choices near ties.

I published the [paired results](comparison.json) and the [six experimental patches](experiments/README.md) so you can check what happened to the saved rows. The installer runs R9.

## Source and tests

[The pins](pins.json) identify the two oMLX archives, resulting package digests and Hugging Face revisions. The installer verifies [four wheels](wheels.sha256), the engine source and [model files](models.sha256). The measured R9 base was [8cf635def](https://github.com/jundot/omlx/commit/8cf635def). The packaged base [7c75ca6ac](https://github.com/jundot/omlx/commit/7c75ca6aca7a6b1f3b6abefaa29e199a911f692e) includes the subsequent version change. The [long build](https://github.com/jundot/omlx/commit/5883092a15e1fe3350fd14203a86d7b0daf5e2a9) has its own pin.

[R9](r9.patch) includes the ordered verification work in [oMLX #7199](https://github.com/jundot/omlx/pull/7199) and [#7200](https://github.com/jundot/omlx/pull/7200), plus the M6 layouts and scheduling changes. The [long patch](long.patch) adds the cleanup step. The custom layout requires an Apple Paravirtual device with `air64_v27`, 24 GiB, the tested SIMD lane mapping and no NAX path. A physical Mac takes a different path. These numbers only describe the virtual M6.

Run `~/glimmer15-q24/venv/bin/python -m unittest discover -s q24` for local recipe tests. On a development checkout at the matching oMLX base, apply the runtime patches in order. Add the matching test patches and use the upstream test environment. The [license note](../LICENSE-NOTE.md) covers the engine, wheels and models.

| Build | Runtime patches | Test patches |
|---|---|---|
| R9 | `r9.patch` | `tests.patch`, `tests-r9.patch` |
| Long | `r9.patch`, `long.patch` | `tests.patch`, `tests-long.patch` |
| Standard target | `r9.patch`, `long.patch`, [standard.patch](standard.patch) | `tests.patch`, `tests-standard.patch` |
