"""Run one warmup and three complete turns on a local Glimmer server."""
import argparse
import json
from pathlib import Path

from check import ask


TASKS = {
    "python": (
        "Implement an LRU cache class in Python with O(1) get and put, with type hints, "
        "then write three unit tests for it.",
        "Add concurrent access and explain the lock boundaries. Provide the complete implementation.",
        "Now add unit tests exercising eviction and concurrent writes. Include the test code.",
    ),
    "prose": (
        "Write an essay on why the Roman Republic collapsed.",
        "Now give a detailed counterargument and supporting historical examples.",
        "Rewrite both arguments as a debate with at least six exchanges.",
    ),
}


def summarize(turns):
    if len(turns) != 3 or any(t["completion"] <= 1 or t["decode_s"] <= 0 for t in turns):
        raise ValueError("Expected three complete, timed answers")

    def rate(rows):
        return sum(t["completion"] - 1 for t in rows) / sum(t["decode_s"] for t in rows)

    return {"decode_tps": rate(turns), "followup_tps": rate(turns[1:]),
            "wall_s": sum(t["wall_s"] for t in turns), "turns": turns}


def run(task, port, context=None):
    messages = []
    if context is not None:
        if not context.strip():
            raise ValueError("Empty context")
        prefix = (context * (144000 // len(context) + 1))[:144000]
        messages.extend([
            {"role": "user", "content": prefix},
            {"role": "assistant", "content": "I have read the text. What would you like me to do?"},
        ])
    ask(port, [{"role": "user", "content": "What is the capital of Italy? Give the city name."}])
    turns = []
    for prompt in TASKS[task]:
        messages.append({"role": "user", "content": prompt})
        turn = ask(port, messages)
        del turn["answer"]
        turns.append(turn)
    return {"task": task, "long_input": context is not None, **summarize(turns)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=TASKS)
    parser.add_argument("--port", type=int, default=8026)
    parser.add_argument("--context", type=Path, help="Repeat or truncate a UTF-8 document to 144,000 characters")
    args = parser.parse_args()
    text = args.context.read_text(encoding="utf-8") if args.context else None
    print(json.dumps(run(args.task, args.port, text), indent=2))
