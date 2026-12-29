"""Transfer the exact model binaries listed in the project's trusted manifest."""

import argparse
import hashlib
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def transfer(action, archive, root=ROOT):
    root = root.resolve()
    manifest = (root / "docs/MODELS.sha256").read_text(encoding="utf8")
    binaries = {}
    for line in manifest.splitlines():
        expected, name = line.split("  ", 1)
        path = root / name
        if path.resolve().parent not in (root / "models", root / "results/head28"):
            raise ValueError(f"Unexpected target: {name}")
        if path.exists() and digest(path) != expected:
            raise ValueError(f"Different local file: {name}. Use a fresh checkout.")
        if path.suffix in {".pt", ".joblib"}:
            binaries[name] = expected
        if not path.exists() and (action != "install" or name not in binaries):
            raise FileNotFoundError(name)
    if action == "pack":
        with ZipFile(archive, "x", ZIP_STORED) as bundle:
            for name in binaries:
                bundle.write(root / name, name)
    elif action == "install":
        with TemporaryDirectory() as temp, ZipFile(archive) as bundle:
            if sorted(bundle.namelist()) != sorted(binaries):
                raise ValueError("Unexpected archive contents")
            for name, expected in binaries.items():
                if bundle.getinfo(name).file_size > 256 * 1024 * 1024:
                    raise ValueError(f"Unexpected model size: {name}")
                staged = Path(temp) / name
                staged.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(name) as src, staged.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                if digest(staged) != expected:
                    raise ValueError(f"Checksum mismatch: {name}")
            for name in binaries:
                target = root / name
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with (
                        (Path(temp) / name).open("rb") as src,
                        target.open("xb") as dst,
                    ):
                        shutil.copyfileobj(src, dst)
    print(f"OK: {action}, {len(binaries)} binaries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["pack", "install", "verify"])
    parser.add_argument("archive", nargs="?", type=Path)
    args = parser.parse_args()
    if args.action != "verify" and not args.archive:
        parser.error("Provide a ZIP path")
    transfer(args.action, args.archive)
