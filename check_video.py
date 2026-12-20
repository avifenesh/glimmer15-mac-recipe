"""Check native video input on the running recipe. Run with the installed Python."""

import argparse
import base64
import json
import re
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import cv2
import numpy as np


def clip(path, colors):
    bgr = {"red": (0, 0, 255), "green": (0, 255, 0), "blue": (255, 0, 0)}
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 8, (384, 384))
    if not writer.isOpened():
        raise SystemExit("OpenCV could not create the test MP4.")
    try:
        for color in colors:
            frame = np.full((384, 384, 3), bgr[color], dtype=np.uint8)
            for _ in range(16):
                writer.write(frame)
    finally:
        writer.release()
    return "data:video/mp4;base64," + base64.b64encode(path.read_bytes()).decode()


def ask(port, url, *, invalid=False):
    content = [
        {"type": "video_url", "video_url": {"url": url}},
        {"type": "text", "text": "List each distinct color in order of appearance. Give only the names."},
    ]
    body = {
        "model": "glimmer15",
        "temperature": 0,
        "max_tokens": 256,
        "chat_template_kwargs": {"reasoning_effort": "low"},
        "messages": [{"role": "user", "content": content}],
    }
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            if invalid:
                raise SystemExit("The server accepted an invalid MP4.")
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if invalid and exc.code == 400:
            exc.close()
            return {"invalid_mp4_status": 400}
        raise SystemExit(f"HTTP {exc.code}: {exc.read(512).decode(errors='replace')}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", nargs="?", type=int, default=8017)
    args = parser.parse_args()
    order = ["blue", "red", "green"]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "clip.mp4"
        forward = clip(path, order)
        reverse = clip(path, order[::-1])
    for expected, url in [(order, forward), (order[::-1], reverse), (order, forward)]:
        result = ask(args.port, url)
        choice = result["choices"][0]
        answer = choice["message"].get("content") or ""
        print(json.dumps({"expected": expected, "answer": answer, "usage": result["usage"]}), flush=True)
        colors = re.findall(r"[a-z]+", answer.lower())
        if choice["finish_reason"] != "stop" or colors != expected:
            raise SystemExit("The answer did not match the frame order.")
    usage = result["usage"]
    cached = usage.get("prompt_tokens_details", {}).get("cached_tokens", 0)
    # The repeated fixture has 1,380 prompt tokens, with two uncached at the end.
    if cached < usage["prompt_tokens"] - 2:
        raise SystemExit("The repeated request did not reuse the full video prefix.")
    malformed = "data:video/mp4;base64," + base64.b64encode(b"invalid mp4").decode()
    print(json.dumps(ask(args.port, malformed, invalid=True)), flush=True)


if __name__ == "__main__":
    main()
