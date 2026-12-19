import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from omlx.model_settings import (
    SETTINGS_VERSION,
    ModelSettingsManager,
    dflash_draft_quant_on,
)


class RecipeSettings(unittest.TestCase):
    def test_new_and_unversioned_settings(self):
        for existing in (False, True):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                state = root / "state"
                state.mkdir()
                path = state / "model_settings.json"
                if existing:
                    old = {"glimmer15": {"dflash_draft_quant_enabled": False}}
                    path.write_text(json.dumps({"models": old}))
                script = Path(__file__).with_name("configure.py")
                subprocess.run([sys.executable, script, root], check=True)
                saved = json.loads(path.read_text())
                self.assertEqual(saved.get("version"), SETTINGS_VERSION)
                model = saved["models"]["glimmer15"]
                self.assertIs(model["dflash_draft_quant_enabled"], True)
                loaded = ModelSettingsManager(state).get_settings("glimmer15")
                self.assertTrue(dflash_draft_quant_on(loaded))
                self.assertIs(loaded.dflash_draft_quant_enabled, True)
                self.assertEqual(loaded.dflash_draft_quant_weight_bits, 4)
                self.assertEqual(loaded.dflash_draft_quant_group_size, 64)
                self.assertEqual(loaded.turboquant_kv_scheme, "affine8")
                self.assertFalse(loaded.turboquant_skip_last)
