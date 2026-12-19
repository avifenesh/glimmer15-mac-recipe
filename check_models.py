"""Check the files used for inference even when hf falls back to a local directory."""
import hashlib
import sys
from pathlib import Path


def verify(root, manifest):
    expected = {}
    for line in manifest.read_text().splitlines():
        digest, name = line.split()
        expected[root / name] = digest
    if not expected:
        raise ValueError("Empty model manifest")
    for name in ("models/glimmer15/chat_template.json", "drafter/mask_embedding.pt"):
        if (root / name).exists():
            raise ValueError(f"Unexpected model override: {name}. Use a clean ROOT.")
    for directory in {path.parent for path in expected}:
        for shard in directory.glob("*.safetensors"):
            if shard not in expected:
                raise ValueError(f"Unexpected weights: {shard}. Use a clean ROOT.")
    for path, digest in expected.items():
        with path.open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() != digest:
                raise ValueError(f"Wrong checksum: {path}. Reinstall into a clean ROOT.")


if __name__ == "__main__":
    try:
        verify(Path(sys.argv[1]), Path(__file__).with_name("models.sha256"))
    except (ValueError, OSError) as error:
        sys.exit(f"Model check failed: {error}")
    print("model and drafter ok")
