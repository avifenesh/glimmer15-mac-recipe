#!/usr/bin/env python3
"""Check answers across concurrent requests with different prompt lengths."""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen


def ask(port, index, token, repeats, temperature):
    filler = "The archive contains weather reports from the coast. " * repeats
    prompt = (
        f"The reference number for this request is {token}.\n{filler}\n"
        "What is the reference number at the very beginning? Reply with just that number."
    )
    body = {
        "model": "glimmer15",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "top_k": 64,
        "top_p": 0.95,
        "max_tokens": 384,
        "chat_template_kwargs": {"reasoning_effort": "low"},
    }
    request = Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=300) as response:
        data = json.load(response)
    choice = data["choices"][0]
    text = choice["message"].get("content") or ""
    numbers = re.findall(r"\d+", text)
    if numbers != [token] or choice["finish_reason"] != "stop":
        raise ValueError(f"Request {index}: expected {token}, got {text[:150]!r} ({choice['finish_reason']})")
    usage = data["usage"]
    return {
        "request": index, "temperature": temperature, "answer": token,
        "prompt_tokens": usage["prompt_tokens"], "completion_tokens": usage["completion_tokens"],
        "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
        "finish_reason": choice["finish_reason"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int, nargs="?", default=8017)
    port = parser.parse_args().port
    cases = [("735182", 12), ("426905", 57), ("981347", 312)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for temperature in (0.0, 1.0):
            requests = [pool.submit(ask, port, i, token, n, temperature) for i, (token, n) in enumerate(cases)]
            results = [req.result() for req in requests]
            print(json.dumps(results), flush=True)


if __name__ == "__main__":
    main()
