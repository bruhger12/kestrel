#!/usr/bin/env python3
"""Build and prepare the full Kestrel engine with the Maia-3 contributor.

The full Kestrel is the C++ search engine plus the Python UCI front-end in
``mate/``. This script builds the engine, creates a repository-local virtual
environment, installs ``mate/requirements.txt``, and downloads the Maia-3
checkpoint into ``.cache/hf`` inside this repository.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(command: list[str], *, env: dict[str, str] | None = None) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, env=env, check=True)


def engine_path() -> Path:
    if os.name == "nt":
        return ROOT / "engine" / "kestrel.exe"
    return ROOT / "engine" / "kestrel"


def find_prebuilt() -> Path | None:
    if os.name != "nt":
        return None
    for path in (
        ROOT / "bin" / "windows-x86_64" / "kestrel-0.1.0-avx2.exe",
        ROOT / "bin" / "windows-x86_64" / "kestrel-0.1.0-generic.exe",
    ):
        if path.exists():
            return path
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-build", action="store_true", help="Do not rebuild engine/")
    parser.add_argument("--skip-install", action="store_true", help="Do not create/install .venv")
    parser.add_argument("--skip-weights", action="store_true", help="Do not download the Maia-3 checkpoint")
    parser.add_argument("--model", default="maia3-5m", help="Maia-3 alias or Hugging Face model")
    parser.add_argument("--venv", default=".venv", help="Virtual environment path inside the repo")
    args = parser.parse_args()

    built = engine_path()
    if not args.skip_build:
        make = shutil.which("make") or shutil.which("mingw32-make")
        if make is None:
            if os.name == "nt" and find_prebuilt() is not None:
                print(
                    "make was not found in PATH; using the checked-in Windows binary.\n"
                    "Install a C++20 toolchain (for example w64devkit) to rebuild engine/.",
                    file=sys.stderr,
                )
            else:
                print(
                    "make was not found in PATH. Install a C++20 toolchain and add it\n"
                    "to PATH, or build engine/ before running this script.",
                    file=sys.stderr,
                )
                raise SystemExit(1)
        else:
            run([make, "-C", str(ROOT / "engine")])

    if not built.exists() and find_prebuilt() is None:
        print(
            "No Kestrel engine binary was found. Build engine/ or install a C++20 "
            "toolchain and rerun.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    venv = Path(args.venv)
    if not venv.is_absolute():
        venv = ROOT / venv
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not args.skip_install:
        if not python.exists():
            run([sys.executable, "-m", "venv", str(venv)])
        run([str(python), "-m", "pip", "install", "-r", str(ROOT / "mate" / "requirements.txt")])

    cache_dir = ROOT / ".cache" / "hf"
    if not args.skip_weights:
        if not python.exists():
            print(
                "The virtual environment is missing. Run without --skip-install first.",
                file=sys.stderr,
            )
            raise SystemExit(1)
        env = os.environ.copy()
        env["HF_HOME"] = str(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        run(
            [
                str(python),
                "-m",
                "maia3.cache",
                "--model",
                args.model,
                "--cache-dir",
                str(cache_dir),
            ],
            env=env,
        )

    engine = built if built.exists() else find_prebuilt()
    assert engine is not None

    print("\nFull Kestrel is ready.")
    print(f"Engine: {engine}")
    print(
        f"UCI front-end: {python} mate/uci.py --engine {engine} --maia {args.model} --device cpu"
    )
    print(
        f"Benchmark: {python} bench/mate_vs_vala.py --games 12 --arms kestrel "
        f"--kestrel {engine}"
    )


if __name__ == "__main__":
    main()
