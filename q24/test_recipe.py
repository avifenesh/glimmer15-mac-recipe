import json
from pathlib import Path
import tempfile
import unittest

from recipe import acquire, configure, check_tree, tree_digest


class RecipeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_unrelated_installation_is_untouched(self):
        existing = self.root / "state" / "model_settings.json"
        existing.parent.mkdir()
        existing.write_text('{"models": {"unrelated": {}}}')
        with self.assertRaises(ValueError):
            acquire(self.root)
        self.assertEqual(json.loads(existing.read_text()), {"models": {"unrelated": {}}})

    def test_two_launches_cannot_share_state(self):
        with acquire(self.root):
            with self.assertRaises(BlockingIOError):
                acquire(self.root)
        with acquire(self.root):
            configure(self.root, "r9", 25)
        base = self.root / "r9" / "state"
        settings = json.loads((base / "settings.json").read_text())
        self.assertEqual(settings["cache"]["ssd_cache_max_size"], "25GB")
        self.assertEqual(settings["scheduler"]["max_concurrent_requests"], 1)
        model = json.loads((base / "model_settings.json").read_text())["models"]["glimmer15"]
        self.assertEqual(model["dflash_draft_model"], str(self.root / "drafter"))
        self.assertEqual(model["turboquant_kv_scheme"], "affine8")
        self.assertTrue(model["vision_encoder_on_demand"])
        self.assertEqual(model["dflash_verify_mode"], "adaptive")
        self.assertIs(model["dflash_draft_quant_enabled"], True)
        self.assertEqual(model["dflash_draft_quant_weight_bits"], 4)
        self.assertEqual(model["dflash_draft_quant_group_size"], 64)
        self.assertIsNone(model["mtp_fixed_depth"])
        self.assertEqual(model["max_context_window"], 262144)
        configure(self.root, "long", 32)
        self.assertTrue((self.root / "long/state/settings.json").exists())
        self.assertEqual(json.loads((base / "settings.json").read_text()), settings)

    def test_recall_build_has_its_own_source_and_cache(self):
        pins = json.loads(Path(__file__).with_name("pins.json").read_text())
        self.assertEqual(pins["standard"]["base"], pins["long"]["base"])
        self.assertEqual(pins["standard"]["patches"], [*pins["long"]["patches"], "standard.patch"])
        self.assertNotEqual(pins["standard"]["tree"], pins["long"]["tree"])
        with acquire(self.root):
            other = configure(self.root, "long", 25)
            state = configure(self.root, "standard", 30)
        self.assertNotEqual(other, state)
        self.assertEqual(json.loads((other / "settings.json").read_text())["cache"]["ssd_cache_max_size"], "25GB")

    def test_unpinned_python_is_rejected(self):
        src = self.root / "omlx"
        src.mkdir()
        (src / "cli.py").write_text("import sys")
        stamp = tree_digest(self.root)
        check_tree(self.root, stamp)
        (src / "extra.py").write_text("import os")
        with self.assertRaises(ValueError):
            check_tree(self.root, stamp)
