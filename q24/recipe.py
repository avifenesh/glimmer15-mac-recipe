"""Install and serve the one-client Glimmer Q24 recipe on Apple Silicon."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_models import verify  # noqa: E402


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def tree_digest(tree):
    h = hashlib.sha256()
    for path in sorted((tree / "omlx").rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink in engine: {path}")
        if path.is_file() and "__pycache__" not in path.parts:
            h.update(path.relative_to(tree).as_posix().encode() + b"\0" + bytes.fromhex(sha(path)))
    return h.hexdigest()


def check_tree(tree, expected):
    if tree_digest(tree) != expected:
        raise ValueError(f"Unexpected oMLX source in {tree}. Install in an empty ROOT.")


def acquire(root):
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".q24.lock"
    if not lock.exists() and any(root.iterdir()):
        raise ValueError(f"{root} belongs to another installation. Set ROOT to an empty directory.")
    handle = lock.open("a")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        raise
    return handle


def fetch(url, path, expected):
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=path.parent) as d:
            stage = Path(d) / "download"
            subprocess.run(["curl", "-fLsS", "--retry", "3", "--max-time", "600",
                            "-o", str(stage), url], check=True)
            if sha(stage) != expected:
                raise ValueError(f"Checksum mismatch for {url}")
            stage.rename(path)
    elif sha(path) != expected:
        raise ValueError(f"Wrong checksum for {path}")


def engine(root, name, spec):
    dest = root / name / "engine"
    if not dest.exists():
        dest.parent.mkdir(exist_ok=True)
        rev = spec["base"]
        archive = root / f"omlx-{rev}.tar.gz"
        fetch(f"https://codeload.github.com/jundot/omlx/tar.gz/{rev}", archive, spec["archive"])
        prefix = f"omlx-{rev}"
        with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
            with tarfile.open(archive, "r:gz") as src:
                files = [item for item in src if item.name.startswith(prefix + "/omlx/")
                         or item.name in {prefix + "/LICENSE", prefix + "/NOTICE"}]
                src.extractall(folder, members=files, filter="data")
            tree = Path(folder) / prefix
            for patch in spec["patches"]:
                subprocess.run(["git", "apply", "--no-index", "--whitespace=error", str(HERE / patch)],
                               cwd=tree, env={**os.environ, "GIT_CEILING_DIRECTORIES": folder}, check=True)
            check_tree(tree, spec["tree"])
            tree.rename(dest)
    check_tree(dest, spec["tree"])
    return dest


def configure(root, name, ssd):
    base = root / name / "state"
    base.mkdir(parents=True, exist_ok=True)
    model = json.loads((HERE / "model_settings.json").read_bytes())
    model["models"]["glimmer15"]["dflash_draft_model"] = str(root / "drafter")
    settings = json.loads((HERE / "server_settings.json").read_bytes())
    if ssd:
        settings["cache"]["ssd_cache_max_size"] = f"{ssd}GB"
    for path, data in (("settings.json", settings), ("model_settings.json", model)):
        (base / path).write_text(json.dumps(data, indent=2) + "\n")
    return base


def install(root, pins):
    python = root / "venv/bin/python"
    if not python.exists():
        subprocess.run(["uv", "venv", "--managed-python", "--python", "3.12", str(root / "venv")],
                       check=True)
    paths = []
    wheels = root / "wheels"
    wheels.mkdir(exist_ok=True)
    for line in (HERE / "wheels.sha256").read_text().splitlines():
        expected, file = line.split()
        path = wheels / file
        fetch(pins["wheels"] + "/" + file, path, expected)
        paths.append(str(path))
    subprocess.run(["uv", "pip", "install", "--python", str(python), "--no-deps",
                    "-r", str(HERE / "requirements.lock"), *paths], check=True)
    for folder, model in pins["models"].items():
        subprocess.run([str(python.with_name("hf")), "download", model["repo"],
                        "--revision", model["revision"], "--local-dir", str(root / folder)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["install", "check", "serve"])
    builds = parser.add_mutually_exclusive_group()
    builds.add_argument("--long", dest="build", action="store_const", const="long",
                        help="Release layout scratch at the next scheduler synchronization")
    builds.add_argument("--standard", dest="build", action="store_const", const="standard",
                        help="Keep target projections in the standard layout for cached 260K recall")
    parser.set_defaults(build="r9")
    parser.add_argument("--port", type=int, default=8026)
    parser.add_argument("--ssd-gib", type=int)
    args = parser.parse_args()
    if platform.system() != "Darwin" or platform.machine() != "arm64" or sys.version_info[:2] != (3, 12):
        parser.error("Requires Apple Silicon and Python 3.12")
    if not 1 <= args.port <= 65535 or (args.ssd_gib is not None and args.ssd_gib <= 0):
        parser.error("Invalid port or SSD size")
    root = Path(os.environ.get("ROOT", "~/glimmer15-q24")).expanduser().resolve()
    name = args.build
    pins = json.loads((HERE / "pins.json").read_bytes())
    spec = pins[name]
    with acquire(root) as lock:
        if args.command == "install":
            engine(root, name, spec)
            install(root, pins)
        tree = root / name / "engine"
        check_tree(tree, spec["tree"])
        verify(root, HERE / "models.sha256")
        print(f"Verified {name}, Q24 and G128 at {root}", flush=True)
        if args.command != "serve":
            return
        base = configure(root, name, args.ssd_gib)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("OMLX_", "PYTHON"))}
        env.update(HF_HUB_OFFLINE="1", PYTHONPATH=str(tree), PYTHONDONTWRITEBYTECODE="1")
        python = str(root / "venv/bin/python")
        os.chdir(tree)
        os.set_inheritable(lock.fileno(), True)
        os.execve(python, [python, "-s", "-m", "omlx.cli", "serve", "--base-path", str(base),
                          "--model-dir", str(root / "models"), "--host", "127.0.0.1",
                          "--port", str(args.port), "--max-concurrent-requests", "1",
                          "--memory-guard", "aggressive", "--hot-cache-max-size", "0"], env)


if __name__ == "__main__":
    main()
