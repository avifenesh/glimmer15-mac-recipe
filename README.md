# Muse Glimmer 1.5 30B on a Mac

**On a 24 GB Mac, use the [Q24 recipe](q24/README.md).** I measured up to 33.84 tokens/s on short Python and 18.48 on short prose with one client on a virtual M6. Q24 has its own [weights](https://huggingface.co/Avifenesh/Muse-Glimmer-1.5-30B-oQ4e-24GB-MLX), installer and SSD cache. The commands below install the larger model.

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

Run `~/glimmer15/venv/bin/python check_batch.py` to check the answers separately. It sends three documents of different lengths with a different reference number in each, first with greedy decoding and then with sampling. It checks that each reply contains the right number and stops normally.

The installer checks the wheels and the SHA-256 hashes of both models' weights, indexes and inference configuration. If the download stops halfway, run `./install.sh` again. For a checksum mismatch, use a fresh `ROOT` for both installation and serving.

The server speaks the OpenAI chat API and listens on this Mac only. Use temperature 1.0, top_p 0.95, top_k 64.

`ROOT`, `PORT`, `SESSIONS` and `CACHE_GB` change the defaults, for example `SESSIONS=2 CACHE_GB=100 ./serve.sh`.

## Video input

For an existing installation, stop the server. Update a Git checkout with `git pull --ff-only`, or download and unpack the latest ZIP. Run `./install.sh` from the updated directory, then restart `./serve.sh`. Keep the same `ROOT` to reuse your weights. Video input is available from `glimmer15-recipe-3` onward.

Send an inline MP4 to `/v1/chat/completions`. This example reads a file on the client. The server accepts a base64 data URI and rejects file paths and remote links.

```python
import base64
import json
from pathlib import Path
from urllib.request import Request, urlopen

clip = base64.b64encode(Path("clip.mp4").read_bytes()).decode("ascii")
parts = [
    {"type": "video_url", "video_url": {"url": f"data:video/mp4;base64,{clip}"}},
    {"type": "text", "text": "What happens first, and what changes at the end?"},
]
body = {"model": "glimmer15", "messages": [{"role": "user", "content": parts}]}
request = Request("http://127.0.0.1:8017/v1/chat/completions",
                  data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
with urlopen(request, timeout=300) as response:
    print(json.load(response)["choices"][0]["message"]["content"])
```

The engine samples at 2 frames per second, up to 64 frames spread across the whole clip. Glimmer reads pairs of frames with timestamps. Brief events can fall between samples. Use a clip with at least two frames, at most 200 MiB before base64 encoding. Video requests can include text. Keep still images and audio out of those requests. The engine ignores the soundtrack.

Video tokens count toward the context limit. Cache keys include the clip and its preprocessing settings. If the decoder cannot seek to a sampled frame, the server rejects the clip.

Run `~/glimmer15/venv/bin/python check_video.py` to test your server. It sends a six-second MP4, reverses the color sequence, then resends the first clip to check cache reuse. It also checks that malformed video returns HTTP 400.

## Text benchmarks

### Installed engine 4

I ran `check.py` on a 64 GB M5 Pro with macOS 27.2, MLX 0.32.5 and the [installed wheels](https://github.com/avifenesh/myron/blob/main/benchmarks/receipts/quant/glimmer15/ceiling/wheel4.json). Median decode was **40.1 tokens/s** for one session and **26.9 tokens/s per session** for three at once. All 15 measured responses reached the 384-token cap. I checked answers separately: `check_batch.py` returned all six reference numbers, and the image cards and video order and replay checks passed.

On a [cached 988K document](https://github.com/avifenesh/myron/blob/main/benchmarks/receipts/quant/glimmer15/ceiling/installed-988k.json), the same installed wheels gave **14.44 tokens/s** for one session and **8.00 tokens/s per session** for three at once. I ran three rounds of each. All 12 responses reached the 512-token cap during reasoning. Longer responses spread the cost of joining a batch over more tokens, so compare the two engine versions using the matched 256-token runs below.

### Three sessions on the same cached document

I ran three rounds of three requests at 988K tokens each on a 64 GB M5 Pro. The [engine 4 source](https://github.com/avifenesh/omlx/compare/glimmer15-recipe-3...glimmer15-recipe-4) reads 6.40 GiB per request to warm the SSD cache, down from 43.12 GiB. It skips earlier sliding-window snapshots while keeping all the global KV. The stored files are unchanged.

| Three rounds, nine responses per build | Engine 3 | Engine 4 source |
|---|---:|---:|
| Median server time to first token per request | 27.49 s | 13.37 s |
| Median decode tokens/s per request | 5.12 | 6.27 |
| Median wall time for all three requests | 80.98 s | 57.65 s |
| Peak process footprint across the run | 45 GB | 45 GB |

I used the same weights, 8-bit KV and sampling settings for both builds. I counted all nine requests per build, including the first round. All 18 responses reached the 256-token limit during reasoning. I checked retrieval separately on the engine 4 source: all three requests at 64K and all three at 988K returned the exact identifier from the first line and stopped normally. [Measurements, commands and memory estimates](https://github.com/avifenesh/myron/tree/main/benchmarks/receipts/quant/glimmer15/ceiling/).

### Earlier builds

M5 Pro, 64 GB, macOS 27.2, MLX 0.32.5. I used 8-bit KV and sampled answers. Rates are decode tokens per second per session. [Raw measurements](https://github.com/avifenesh/myron/tree/main/benchmarks/receipts/quant/glimmer15/recipe/).

| Engine `glimmer15-recipe-2` | Median | Best |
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
| 24 GB | [Q24](q24/README.md) serves one session with a 262,144-token window. I tested a 260,353-token prompt. The cold run answered all three questions but ran short of SSD space for prefix reuse. |

The 48 GB estimate assumes 40 GB available to the GPU. The stock macOS limit and other apps can reduce that budget.

Stored sessions take about 46 GB of disk per 1M tokens.

## Know this

- An earlier oMLX release caused [kernel panics on an M2 Ultra](https://github.com/jundot/omlx/issues/435). When one session finishes alongside others, this build waits 50 ms after synchronization before clearing each large layer's buffers. I saw no crash on my M5 Pro. I have not verified the delay on the affected hardware. See [the draft fix](https://github.com/jundot/omlx/pull/6666).
- Engine 2 [rejected video](https://github.com/avifenesh/myron/blob/main/benchmarks/receipts/quant/glimmer15/recipe/video-engine2.json). The [frame-order and replay check](https://github.com/avifenesh/myron/blob/main/benchmarks/receipts/quant/glimmer15/recipe/video-engine3.json) passed on engine 3.
- Greedy text can differ when two tokens are nearly tied, as in stock oMLX.

- The recipe leaves today's date out of the prompt. Changing the date at midnight invalidates the cached prefix. Include the date in your question when it matters.

## The engine

Tag [`glimmer15-recipe-4`](https://github.com/avifenesh/omlx/tree/glimmer15-recipe-4) of my oMLX fork: oMLX main at `ac72c2f8` plus the changes in [CHANGES.md](CHANGES.md). `./upstream.sh` shows which pull requests have merged. The installer uses the exact versions in `pins.env`.
