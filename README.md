# Muse Glimmer 1.5 30B on a Mac

Meta's Muse Glimmer 1.5 30B with its drafter, 8-bit KV and up to three sessions at once, on one Mac with Apple Silicon. The engine is oMLX with my changes, pinned and prebuilt. It does not wait for any of them to be merged.

## Install

Needs macOS 15 or newer, [uv](https://docs.astral.sh/uv/getting-started/installation/) and 25 GB of disk, plus disk for stored sessions. No Xcode.

```bash
./install.sh            # engine and models into ~/glimmer15, about 19 GB of downloads
./serve.sh              # http://127.0.0.1:8017/v1, model name glimmer15
python3 check.py        # in a second terminal: an answer, then the speed of one and three sessions
```

The server speaks the OpenAI chat API and listens on this Mac only. Use temperature 1.0, top_p 0.95, top_k 64.

`ROOT`, `PORT`, `SESSIONS` and `CACHE_GB` change the defaults, for example `SESSIONS=2 CACHE_GB=100 ./serve.sh`.

## Measured

M5 Pro, 64 GB, macOS 27.2, installed by this recipe. Sampled answers, 8-bit KV. tok/s of each session, median and best:

| | This recipe | oMLX 0.8.7 |
|---|---|---|
| One session, short prompts | 40.2 | 24.0 |
| Three sessions, short prompts | 25.1, up to 30.3 | 13.4, up to 13.7 |
| Three sessions, 64K-token document | 17.6, up to 20.8 | 11.9, up to 12.1 |
| One session, 988K tokens | 14.2, up to 14.6 | not measured |
| Three sessions, 988K tokens | 5.4, up to 6.8 | not measured |

- First read of a 64K-token document: 167 s. The next turn on it: 2.1 s.
- First read of 988K tokens: about 2 hours, once. The session is stored on disk and the next turn starts in about 7 s, also after a restart.
- Memory: 20 GB loaded, 45 GB at the peak of three 988K-token sessions.

## What fits which Mac

| Memory | Context in total, all sessions |
|---|---|
| 64 GB | three sessions of 988K tokens, measured |
| 48 GB | about 2.3M tokens, for example two of 1M or three of 750K. An estimate, not run on a 48 GB Mac |

macOS limits how much memory the GPU may use. A 48 GB Mac will need the limit raised for long sessions: `sudo sysctl iogpu.wired_limit_mb=40960` gives the GPU 40 GB until the next restart. That value is not tested.

Stored sessions take about 46 GB of disk per 1M tokens.

## Know this

- When a long session finishes next to others, the engine frees its GPU memory within a second. oMLX waits eight steps there, because in March 2026 an immediate release crashed some M1 and M2 Macs. This build waits 50 ms per layer first, longer than the 10 to 40 ms that race needed. I saw no crash on an M5 Pro with macOS 27.2. Older chips and macOS versions are not tested. The question is open in [jundot/omlx#6666](https://github.com/jundot/omlx/pull/6666).
- Tested on one Mac, an M5 Pro. Older chips have no tensor unit and will be slower.
- Text and images work. Video input is not tested.
- Greedy text can differ when two tokens are nearly tied, as in stock oMLX.

- The model is not told today's date. Its template puts the date at the top of every prompt, and at midnight that would make every stored session unusable and read again. If an answer needs the date, put it in the question.

## The engine

Tag [`glimmer15-recipe-2`](https://github.com/avifenesh/omlx/tree/glimmer15-recipe-2) of my oMLX fork: oMLX main at `ac72c2f8` plus the changes in [CHANGES.md](CHANGES.md). `./upstream.sh` shows which are merged. When all of them are in an oMLX release, stock oMLX replaces this build. Until then nothing here changes by itself.
