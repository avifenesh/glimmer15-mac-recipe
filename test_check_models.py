import hashlib
import tempfile
import unittest
from pathlib import Path

from check_models import verify


class VerifyModels(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.manifest = self.root / "models.sha256"
        self.files = ["models/glimmer15/config.json", "drafter/model.safetensors"]
        for name in self.files:
            path = self.root / name
            path.parent.mkdir(parents=True)
            path.write_bytes(b"pinned")
        digest = hashlib.sha256(b"pinned").hexdigest()
        self.manifest.write_text("".join(f"{digest}  {name}\n" for name in self.files))

    def test_complete(self):
        verify(self.root, self.manifest)

    def test_incomplete_offline_download(self):
        (self.root / self.files[1]).unlink()
        with self.assertRaises(FileNotFoundError):
            verify(self.root, self.manifest)

    def test_stale_configuration(self):
        (self.root / self.files[0]).write_bytes(b"stale!")
        with self.assertRaisesRegex(ValueError, "Wrong checksum"):
            verify(self.root, self.manifest)

    def test_old_shard(self):
        (self.root / "models/glimmer15/extra.safetensors").touch()
        with self.assertRaisesRegex(ValueError, "Unexpected weights"):
            verify(self.root, self.manifest)

    def test_override_files(self):
        for name in ("models/glimmer15/chat_template.json", "drafter/mask_embedding.pt"):
            with self.subTest(name=name):
                path = self.root / name
                path.touch()
                try:
                    with self.assertRaisesRegex(ValueError, "Unexpected"):
                        verify(self.root, self.manifest)
                finally:
                    path.unlink()
