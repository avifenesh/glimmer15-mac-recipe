import io
import json
import unittest
from unittest.mock import patch

from bench import run, summarize
from check import ask


class BenchTest(unittest.TestCase):
    def test_roll_and_pool_times(self):
        def simulated(port, messages):
            self.assertEqual(port, 8026)
            n = len(messages)
            if n == 3:
                self.assertEqual(messages[1]["reasoning_content"], "prior thought")
            messages.append({"role": "assistant", "content": "reply", "reasoning_content": "prior thought"})
            return {"completion": n + 1, "decode_s": 2 if n < 5 else 6, "wall_s": 7,
                    "first_s": 5 if n < 5 else 1, "answer": "reply"}

        with patch("bench.ask", simulated):
            result = run("python", 8026)
        self.assertEqual(len(result["turns"]), 3)
        self.assertAlmostEqual(result["decode_tps"], 9 / 10)
        self.assertAlmostEqual(result["followup_tps"], 8 / 8)
        self.assertNotIn("reply", json.dumps(result))
        with self.assertRaises(ValueError):
            summarize([{"completion": 1, "decode_s": 0.0, "wall_s": 1.0}] * 3)

    def test_stream_keeps_reasoning_and_counts_first_event_once(self):
        events = [
            {"choices": [{"delta": {"reasoning_content": "thinking"}}]},
            {"choices": [{"delta": {"content": "answer"}, "finish_reason": "stop"}]},
            {"choices": [], "usage": {"completion_tokens": 11, "prompt_tokens": 8}},
        ]
        wire = "".join("data: " + json.dumps(e) + "\n\n" for e in events)
        history = [{"role": "user", "content": "question"}]
        with patch("check.urlopen", return_value=io.BytesIO(wire.encode())), \
                patch("check.time.monotonic", side_effect=[0, 2, 5]):
            result = ask(8026, history)
        self.assertEqual(result["decode_s"], 3)
        self.assertEqual(history[-1], {"role": "assistant", "reasoning_content": "thinking", "content": "answer"})
