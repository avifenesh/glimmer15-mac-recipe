# Muse Glimmer 1.5 30B on a Mac

I ran three sessions of Meta's Muse Glimmer 1.5 30B at 988K tokens each on a 64 GB M5 Pro. The recipe installs the [oQ4e model](https://huggingface.co/Avifenesh/Muse-Glimmer-1.5-30B-oQ4e-MLX), its [DFlash drafter](https://huggingface.co/Avifenesh/Muse-Glimmer-1.5-30B-INT4-assistant-MLX-g128) and my prebuilt oMLX fork with 8-bit KV. The engine stays pinned as upstream changes.

## Install

Needs Apple Silicon, macOS 15 or newer, [uv](https://docs.astral.sh/uv/getting-started/installation/) and 25 GB of disk, plus space for stored sessions. You can [download the source](https://github.com/avifenesh/glimmer15-mac-recipe/archive/refs/heads/main.zip) and unpack it, or use Git:

```bash
git clone https://github.com/avifenesh/glimmer15-mac-recipe.git
cd glimmer15-mac-recipe
```

From the recipe directory:

```bash
./install.sh            # about 19 GB of model downloads into ~/glimmer15
./serve.sh              # http://127.0.0.1:8017/v1, model name glimmer15
```

In a second terminal, from the same recipe directory, run `~/glimmer15/venv/bin/python check.py`. It warms the model, then measures one session and three at once. For a different port, pass it as an argument to `check.py`.

The installer checks the wheels and the SHA-256 hashes of both models' weights, indexes and inference configuration. If the download stops halfway, run `./install.sh` again. For a checksum mismatch, use a fresh `ROOT` for both installation and serving.

The server speaks the OpenAI chat API and listens on this Mac only. Use temperature 1.0, top_p 0.95, top_k 64.

`ROOT`, `PORT`, `SESSIONS` and `CACHE_GB` change the defaults, for example `SESSIONS=2 CACHE_GB=100 ./serve.sh`.

## Measured

M5 Pro, 64 GB, macOS 27.2, MLX 0.32.5. I used 8-bit KV and sampled answers. Rates are decode tokens per second per session. [Raw measurements](https://github.com/avifenesh/myron/tree/main/benchmarks/receipts/quant/glimmer15/recipe/).

| Current engine (`glimmer15-recipe-2`) | Median | Best |
|---|---|---|
| One session, short prompts | 40.4 | 45.9 |
| Three sessions, short prompts | 24.7 | 30.0 |
| Three sessions, 64K tokens each, warm | 17.6 | 18.6 |
| Three sessions, 988K tokens each | 5.4 | 6.8 |

I ran `check.py` on the public wheels with local copies of the pinned models. It measures six single requests and three batches of three, after warmup. All 15 answers reached the 384-token cap. This measures decode speed; the earlier eight-prompt benchmark below uses different prompts.

At 64K the first token took 163 s on a cold read and 2.08 s on the next turn. The warm result covers four rounds after the first. Across all five rounds the median was 17.4 tok/s per session.

The 988K test used three rounds of three 256-token answers on the same cached document. The process peaked at 45 GB. In a [separate cache test](https://github.com/avifenesh/myron/tree/main/benchmarks/receipts/quant/glimmer15/full-cache/), time to first token was 2 h 04 min on the first read, 7.4 s on the next turn and 10.8 s after a server restart.

### Earlier engine comparison

These runs used `glimmer15-recipe-1`, before the [memory release delay](https://github.com/avifenesh/omlx/compare/glimmer15-recipe-1...glimmer15-recipe-2). The [stock baseline](https://github.com/avifenesh/myron/tree/main/benchmarks/receipts/quant/glimmer15/upstream/) was oMLX at `ac72c2f8`. Both recipe builds quantized the drafter's remaining 11 BF16 linear layers to 4 bits in groups of 64 at load. Stock left those layers in BF16. The comparison includes that difference, so it cannot isolate the speedup from the engine changes.

| Workload | Recipe 1 | Stock |
|---|---:|---:|
| One session, short prompts, total tokens / decode time | 40.2 | 24.0 |
| Three sessions, short prompts, median | 25.1 | 13.4 |
| Three sessions, 64K tokens, warm median | 17.6 | 11.9 |
| One session, 988K tokens, warm median | 14.2 | unmeasured |
| Three sessions, 988K tokens, median | 5.5 | unmeasured |

The single-session short run used 9,216 tokens over 24 answers. Warm medians exclude the first round. The three-session 988K medians include every round.

## What fits which Mac

| Memory | Context in total, all sessions |
|---|---|
| 64 GB | three sessions of 988K tokens, measured |
| 48 GB | about 2.3M tokens, for example two of 1M or three of 750K. An estimate, not run on a 48 GB Mac |

The 48 GB estimate assumes 40 GB available to the GPU. The stock macOS limit and other apps can reduce that budget.

Stored sessions take about 46 GB of disk per 1M tokens.

## Know this

- An earlier oMLX release caused [kernel panics on an M2 Ultra](https://github.com/jundot/omlx/issues/435). When one session finishes alongside others, this build waits 50 ms after synchronization before clearing each large layer's buffers. I saw no crash on my M5 Pro. I have not verified the delay on the affected hardware. See [the draft fix](https://github.com/jundot/omlx/pull/6666).
- Text and images passed the checks. The pinned engine [rejects video input](https://github.com/avifenesh/myron/blob/main/benchmarks/receipts/quant/glimmer15/recipe/video-engine2.json) for Glimmer with HTTP 400.
- Greedy text can differ when two tokens are nearly tied, as in stock oMLX.

- The recipe leaves today's date out of the prompt. Changing the date at midnight invalidates the cached prefix. Include the date in your question when it matters.

## The engine

Tag [`glimmer15-recipe-2`](https://github.com/avifenesh/omlx/tree/glimmer15-recipe-2) of my oMLX fork: oMLX main at `ac72c2f8` plus the changes in [CHANGES.md](CHANGES.md). `./upstream.sh` shows which are merged. When all of them are in an oMLX release, stock oMLX replaces this build. Until then nothing here changes by itself.
