# What the engine adds to oMLX main ac72c2f8

| Change | Upstream |
|---|---|
| Keep MLX's own matmul in a verify where it is faster | [#6641](https://github.com/jundot/omlx/pull/6641) |
| A faster attention kernel over 8-bit KV for several rows | [#6651](https://github.com/jundot/omlx/pull/6651) |
| Skip the last layer's unread attention output while reading a prompt | [#6652](https://github.com/jundot/omlx/pull/6652) |
| No stop per layer while a session is short | [#6655](https://github.com/jundot/omlx/pull/6655) |
| Right mask for a batch whose sliding window wrapped | [#6656](https://github.com/jundot/omlx/pull/6656) |
| Each session in a batch rolls back by its own count | [#6657](https://github.com/jundot/omlx/pull/6657) |
| Sessions that decode together all use the drafter | [#6662](https://github.com/jundot/omlx/pull/6662) |
| Prefill's temporary files no longer push a session out of the cache | [#6664](https://github.com/jundot/omlx/pull/6664) |
| The cache never drops the start of a session first | [#6665](https://github.com/jundot/omlx/pull/6665) |
| A finished session leaves without a memory spike | [#6666](https://github.com/jundot/omlx/pull/6666) |
| A joining session leaves less freed memory behind | branch `perf/batch-join-per-layer` |
| Long sessions grow one layer at a time | branch `perf/packed-batch-early-growth` |
| Native video input for Muse Glimmer: paired frames, timestamps and per-clip cache keys | [engine 3](https://github.com/avifenesh/omlx/compare/glimmer15-recipe-2...glimmer15-recipe-3) |

Build the wheels yourself: check out the tag on a Mac with full Xcode and run `MACOSX_DEPLOYMENT_TARGET=15.0 OMLX_WITH_CUSTOM_KERNEL=1 pip wheel --no-deps .` with Python 3.12.
