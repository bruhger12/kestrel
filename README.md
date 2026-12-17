<div align="center">
  <img src="assets/kestrel-logo.svg" width="220" alt="Kestrel chess engine logo" />
  <h1>Kestrel</h1>
  <p><strong>A UCI chess engine built for human opposition.</strong></p>
  <p>
    <img src="https://img.shields.io/badge/license-MIT-2ea44f?style=flat-square" alt="MIT license" />
    <img src="https://img.shields.io/badge/base-Patricia%205.1-8E1016?style=flat-square" alt="Based on Patricia 5.1" />
    <img src="https://img.shields.io/badge/status-alpha-C98B2E?style=flat-square" alt="Alpha status" />
    <img src="https://img.shields.io/badge/platform-Windows%20x86--64-555?style=flat-square" alt="Windows x86-64" />
  </p>
</div>

## Overview

Kestrel is a free, open-source UCI chess engine derived from
[Patricia 5.1](https://github.com/Adam-Kulju/Patricia) by Adam Kulju. It inherits
Patricia's search, embedded NNUE evaluation, and UCI interface. The project's
long-term goal is to choose moves that are difficult for human opponents to
defend, rather than simply maximizing an engine evaluation.

Kestrel is an engine, not a chess GUI. Use it with any UCI-compatible chess
interface, or drive it directly from a terminal.

## Status

**Current build: 0.1.0 (alpha).** The C++ search engine builds, speaks UCI,
and includes a working Windows binary. It inherits Patricia's human/weakened
mode, selected with `Skill_Level` values 1–20; at the default `Skill_Level 21`
it plays full-strength Patricia 5.1. The full Kestrel with the Maia-3
contributor is the Python UCI front-end under [`mate/`](mate/): it launches the
C++ engine and uses Maia-3 to model the opponent's replies. The checked-in C++
binary alone is only the Patricia-derived search backend. No independent
Kestrel rating or strength claim is being made.

## Files

| Path | Contents |
| --- | --- |
| `engine/` | Patricia-derived C++20 source, NNUE networks, and Makefile |
| `bin/windows-x86_64/kestrel-0.1.0-avx2.exe` | Precompiled Windows x86-64 binary |
| `mate/` | Full Maia-3-aware, mate-distance Python UCI front-end |
| `mate/MAIA3.md` | Maia-3 dependency, checkpoint, and license notes |
| `setup_full.py` | Build and prepare the engine, Python environment, and checkpoint |
| `bench/` | Paired Kestrel-vs-Vala mate-speed benchmark harness |
| `assets/kestrel-logo.svg` | Kestrel logo |
| `tests/uci-smoke.ps1` | UCI handshake smoke test |
| `tests/test_selector_modes.py` | Unit tests for the Python selector modes |
| `SHA256SUMS` | SHA-256 checksum for the checked-in binary |
| `LICENSE` | MIT license and original Patricia notice |
| `AUTHORS` | Engine, fork, and logo credits |
| `CONTRIBUTING.md` | Build, test, and pull-request guidance |

## Download

The precompiled Windows x86-64 build is available here:

**[kestrel-0.1.0-avx2.exe](bin/windows-x86_64/kestrel-0.1.0-avx2.exe)**

SHA-256:

```text
b0051dec8ceea129e0e3fef33b0c9e6df5de185b1b406df291f31fd6073f5b58
```

This binary targets x86-64-v3 and requires AVX2 and BMI2. The NNUE networks are
embedded in the executable, so there are no runtime files to download. There is
no installer; place the executable wherever you keep your engines and select it
from your UCI client. This executable is the search backend; the full Maia-aware
Kestrel is launched through `mate/uci.py` as described below.

## Building from source

### Requirements

- A C++20 compiler (`g++` or `clang++`)
- GNU Make
- Windows: a MinGW-w64 toolchain. The checked binary was produced with GCC
  16.2.0 from [w64devkit](https://github.com/skeeto/w64devkit).

### Build

From the repository root:

```bash
make
```

Or build the engine directly:

```bash
make -C engine
```

The output is `engine/kestrel.exe` on Windows and `engine/kestrel` on
Unix-like systems. To use Clang instead of GCC:

```bash
make -C engine CXX=clang++
```

The default x86-64 build uses `-march=x86-64-v3` (AVX2 and BMI2). For a native
build, a different target, or a generic binary, override `CXXFLAGS` in
`engine/Makefile`.

To remove build products:

```bash
make -C engine clean
```

## Build full Kestrel (Maia-aware)

The full Kestrel with the Maia-3 contributor is the Python UCI front-end in
`mate/` plus the C++ search engine. You need a built engine, Python 3.11 or
3.12, and Git and network access for the pinned Maia-3 package and its
external checkpoint.

From the repository root the quickest path is:

```bash
python setup_full.py
```

`setup_full.py` builds the C++ engine with `make`, creates `.venv`, installs
`mate/requirements.txt`, and downloads the default `maia3-5m` checkpoint into
`.cache/hf` inside the repository. On Windows, if `make` is not in `PATH`, use
`python setup_full.py --skip-build` to use the checked-in Windows binary.

The manual steps are:

```bash
# 1. Build the search engine (or use the checked-in Windows binary)
make

# 2. Install the Python Maia-3 front-end dependencies
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r mate/requirements.txt

# 3. Download the checkpoint into the repository
.venv/Scripts/python.exe -m maia3.cache --model maia3-5m --cache-dir .cache/hf

# 4. Run the full mate-aware UCI engine
.venv/Scripts/python.exe mate/uci.py --maia maia3-5m --device cpu
```

If no `--engine` is given, `mate/uci.py` uses the built engine when present,
then the checked-in Windows binary. Pass `--engine PATH` to select a binary.

On Linux or macOS use `make` and `.venv/bin/python`; the built engine is
`engine/kestrel`. The Maia-3 checkpoint is an external download and is not
included in this MIT-licensed repository. See [`mate/MAIA3.md`](mate/MAIA3.md)
for checkpoint names, cache behavior, and the AGPL-3.0 notice.

## Usage

Kestrel communicates over the Universal Chess Interface. Connect it to a UCI
client such as BanksiaGUI, Cute Chess, Arena, En Croissant, or Nibbler. Kestrel
does not draw a board or manage a game database.

A minimal terminal session looks like this:

```text
$ ./kestrel.exe
uci
isready
position startpos
go movetime 1000
quit
```

The engine also exposes Patricia's command-line test commands:

```bash
./kestrel.exe bench
./kestrel.exe perft 5
```

Use `perft` with the depth you want to verify; `bench` runs the engine's
built-in benchmark.

## Full Maia-aware UCI front-end

The [`mate/`](mate/) front-end wraps the C++ engine and changes move selection:
Kestrel generates MultiPV candidates, Maia-3 supplies the modeled reply, and a
short Kestrel leaf search ranks the candidate by mate distance. It is a Python
UCI engine, so a GUI must launch the Python command, not just `kestrel.exe`.

```bash
.venv/Scripts/python.exe mate/uci.py --maia maia3-5m --device cpu
```

On Linux or macOS use `.venv/bin/python`. The front-end selects the built engine
when present, then the checked-in Windows binary; pass `--engine PATH` to choose
a specific binary.

The accepted fixed-depth 12-seed configuration against Maia-3 at 1500 Elo
totals **182 moves to mate** (mean **15.17**), with 12/12 wins. That is a local
benchmark result, not a rating or a universal strength claim. See
[`bench/RESULTS.md`](bench/RESULTS.md) for the exact result and settings.

See [`mate/README.md`](mate/README.md) for options and limitations.

## UCI options

| Option | Type | Default | Range / notes |
| --- | --- | --- | --- |
| `Hash` | spin | 32 | 1–131072 MB |
| `Threads` | spin | 1 | 1–1024 |
| `SyzygyPath` | string | `null` | Path to Syzygy tablebases |
| `MultiPV` | spin | 1 | 1–255 |
| `Skill_Level` | spin | 21 | 1–21 |
| `Move_Overhead` | spin | 50 | 0–5000 ms |
| `UCI_Chess960` | check | `false` | Enable Chess960 mode |

These options are inherited from Patricia 5.1. The Python Maia-aware front-end
adds its own options; see [`mate/README.md`](mate/README.md).

## Strength and style

Kestrel 0.1.0 inherits Patricia 5.1's search and NNUE evaluation. It has not
been independently rated, and this repository does not publish a Kestrel
rating. The inherited `Skill_Level` human mode deliberately accepts evaluation
and material loss to play less like a perfect engine; it is not the Maia-aware
selector, and it is not optimized to minimize moves to mate. The purpose of the
fork is to add that separate human-opponent move-selection layer on top of the
baseline. The Maia-aware `mate/` front-end is that layer; the checked C++
binary remains a Patricia 5.1 baseline with a new identity and build
configuration.

## Relationship to Patricia

Kestrel is derived from Patricia 5.1 by Adam Kulju and is distributed under the
same MIT license. Kestrel is not affiliated with or endorsed by Adam Kulju. The
original copyright and permission notice is preserved in [`LICENSE`](LICENSE).

## Testing

On Windows, run the UCI smoke test from the repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests/uci-smoke.ps1
```

The test starts the checked-in binary, sends `uci` and `quit`, and verifies the
engine identity and `uciok` response.

The Python selector tests do not need Maia-3 or an engine:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Keep changes focused, build and test
the engine before opening a pull request, and submit only code that can be
distributed under the MIT license.

## Acknowledgements

- **Adam Kulju** for Patricia 5.1, the engine this fork is built from.
- **CSSLab** for Maia-3, used as an external opponent model.
- **Ferran Sayol** for the CC0 kestrel silhouette used in the logo.
- Patricia's original acknowledgements remain relevant to the inherited engine.

## License

Kestrel is released under the MIT License. See [`LICENSE`](LICENSE) for the
full text and the original Patricia copyright notice. The external Maia-3
package and checkpoint are not covered by this license; see
[`mate/MAIA3.md`](mate/MAIA3.md).

> **Not part of the license:** Kestrel accepts no responsibility for bruised
egos. The actual legal terms are the MIT text in [`LICENSE`](LICENSE).
