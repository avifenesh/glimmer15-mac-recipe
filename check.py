#!/usr/bin/env python3
"""Check a running server: an answer, the speed of one session, then of three at once.

usage: python3 check.py [PORT]
Sampling is the model card's: temperature 1.0, top_p 0.95, top_k 64.
"""
import json
import secrets
import statistics
import sys
import threading
import urllib.request

PORT = sys.argv[1] if len(sys.argv) > 1 else "8017"
PROMPTS = ["Implement an LRU cache class in Python with O(1) get and put, with type hints, then write three unit tests for it.",
           "Write a 400-word essay on why the Roman Republic collapsed.",
           "Write a Go function that reverses a singly linked list in place, with a short table-driven test."]


def ask(prompt, out, index):
    body = {"model": "glimmer15", "max_tokens": 384, "temperature": 1.0, "top_p": 0.95, "top_k": 64,
            "messages": [{"role": "user", "content": f"Session {secrets.token_hex(8)}.\n\n{prompt}"}]}
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        out[index] = json.load(resp)["usage"]["generation_tokens_per_second"]


def together(prompts):
    out = [None] * len(prompts)
    threads = [threading.Thread(target=ask, args=(p, out, i)) for i, p in enumerate(prompts)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if None in out:
        sys.exit("a request failed, see the server's output")
    return out


together(PROMPTS[:1])  # loads the model and compiles the kernels
together(PROMPTS)
one = [together([p])[0] for p in PROMPTS * 2]
three = [x for _ in range(3) for x in together(PROMPTS)]
print(f"one session:    {statistics.median(one):5.1f} tok/s median, up to {max(one):.1f}")
print(f"three at once:  {statistics.median(three):5.1f} tok/s each, up to {max(three):.1f}")
