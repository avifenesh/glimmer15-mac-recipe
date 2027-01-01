"""Check three streamed answers with the actual previous messages."""
import argparse
import json
import re
import time
from urllib.request import Request, urlopen


def ask(port, messages):
    request = {
        "model": "glimmer15",
        "messages": messages,
        "temperature": 0.0,
        "reasoning_effort": "low",
        "chat_template_kwargs": {"reasoning_effort": "low", "current_date": "2026-12-24"},
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    req = Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                  json.dumps(request).encode(), {"Content-Type": "application/json"})
    start = time.monotonic()
    first = usage = finish = None
    text = {"content": "", "reasoning_content": ""}
    with urlopen(req, timeout=540) as response:
        for raw in response:
            if not raw.startswith(b"data: "):
                continue
            if raw.strip() == b"data: [DONE]":
                break
            event = json.loads(raw[6:])
            if event.get("error"):
                raise RuntimeError(event["error"])
            usage = event.get("usage") or usage
            for choice in event.get("choices", []):
                finish = choice.get("finish_reason") or finish
                delta = choice.get("delta") or {}
                for key in text:
                    if delta.get(key):
                        if first is None:
                            first = time.monotonic()
                        text[key] += delta[key]
    end = time.monotonic()
    if not first or finish != "stop" or not usage or not text["content"].strip():
        raise RuntimeError(f"Incomplete response, finish={finish} usage={usage}")
    messages.append({"role": "assistant", **{k: v for k, v in text.items() if v}})
    return {
        "answer": text["content"].strip(),
        "prompt": usage["prompt_tokens"],
        "completion": usage["completion_tokens"],
        "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
        "first_s": first - start,
        "decode_s": end - first,
        "wall_s": end - start,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8026)
    p.add_argument("--long-input", action="store_true", help="Add about 33K prompt tokens")
    args = p.parse_args()
    messages = []
    filler = "The archive contains weather reports from the coast. " * 3650 if args.long_input else ""
    prompts = [
        ("The ticket number is 735182.\n" + filler + "\nGive only the ticket number.", "735182"),
        ("What are its last three digits? Give only the digits.", "182"),
        ("Repeat the complete original number. Give only the digits.", "735182"),
    ]
    for i, (prompt, expected) in enumerate(prompts, 1):
        messages.append({"role": "user", "content": prompt})
        result = ask(args.port, messages)
        print(json.dumps({"turn": i, **result}), flush=True)
        if re.findall(r"\d+", result["answer"]) != [expected]:
            raise ValueError(f"Wrong answer on turn {i}. Expected {expected}.")


if __name__ == "__main__":
    main()
