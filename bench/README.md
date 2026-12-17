# Mate-speed benchmark

`mate_vs_vala.py` compares Kestrel's mate-aware selector, and optionally Vala,
against the **same Maia-3 opponent**:

- **Kestrel mate-aware**: `mate/kestrel_mate.py`, Maia-3 reply model,
  mate-distance ranking.
- **Vala** (optional): the real `vala.bot.vala_move` selector from a separate
  local Vala checkout.

Both arms play White from the standard start position. Maia-3 at the requested
Elo plays Black by sampling its policy. Each game seed is reused across arms, so
the opponent model and random stream are matched as closely as the different
move sequences allow. Kestrel-only runs do not need Vala.

## Why Vala uses the Kestrel binary

Vala's vendored `bin/patricia` is a Linux ELF binary and cannot run on this
Windows host. The benchmark passes the Kestrel/Patricia 5.1 binary to Vala's
`PatriciaPool`, so Vala's real selector and Kestrel's selector use the same
search engine. This measures the selection layer, not a difference between two
engine builds.

## Run

From the Kestrel repository root, use the repository `.venv` (run
`python setup_full.py` first; see [`../mate/README.md`](../mate/README.md)):

```bash
.venv/Scripts/python.exe bench/mate_vs_vala.py \
  --games 12 --arms kestrel --out out/kestrel-mate-12
```

On Linux or macOS use `.venv/bin/python`. The default arm is `kestrel`; the
Kestrel-only benchmark needs no Vala checkout. To include Vala, pass
`--arms kestrel,vala --vala-root /path/to/vala`; that optional arm requires a
separate Vala checkout and its dependencies.

By default `--kestrel` points at the checked-in Windows binary. To use a binary
built from source, pass `--kestrel engine/kestrel.exe` (Windows) or
`--kestrel engine/kestrel` (Linux/macOS).

Deep mate-distance mode:

```bash
.venv/Scripts/python.exe bench/mate_vs_vala.py \
  --games 12 --arms kestrel \
  --kestrel-root-ms 500 --kestrel-leaf-ms 300 \
  --kestrel-deep --kestrel-deep-root-ms 500 \
  --out out/kestrel-deep
```

Deterministic fixed-depth run:

```bash
.venv/Scripts/python.exe bench/mate_vs_vala.py \
  --games 12 --arms kestrel \
  --kestrel-root-depth 18 --kestrel-leaf-depth 15 \
  --kestrel-deep-root-depth 18 --kestrel-threads 1 \
  --kestrel-multipv 4 --kestrel-deep --kestrel-deep-multipv 1 \
  --kestrel-override-min-cp 50 \
  --kestrel-early-after 4 --kestrel-early-before 4 --kestrel-early-override-min-cp 45 \
  --kestrel-micro-after 5 --kestrel-micro-before 5 --kestrel-micro-override-min-cp 56 \
  --kestrel-mid-after 7 --kestrel-mid-before 8 --kestrel-mid-override-min-cp 45 \
  --kestrel-prelate-after 11 --kestrel-prelate-before 11 --kestrel-prelate-override-min-cp 103 \
  --kestrel-late-after 12 --kestrel-late-override-min-cp 55 \
  --out out/kestrel-det-12
```

`out/` is generated evidence and is not committed.

By default the harness starts a fresh Kestrel process before every game, so
search hash does not carry between seeds and each game is independently
reproducible. This is now the accepted protocol. Pass
`--no-kestrel-reset-per-game` only to reproduce the older cross-game-hash runs.

## Selector experiment flags

The opt-in modes are disabled by default so the accepted 182 baseline is
unchanged. Add the relevant flag to a fixed-depth command:

- `--kestrel-policy-scaled-threshold`
- `--kestrel-policy-consistent-override`
- `--kestrel-trap-only-override`
- `--kestrel-weighted-top-k N`
- `--kestrel-minimax-replies`
- `--kestrel-prefer-forced-mate`
- `--kestrel-trap-candidate`
- `--kestrel-speed-to-mate`
- `--kestrel-check-candidate`
- `--kestrel-capture-candidate` / `--kestrel-capture-limit N`
- `--kestrel-capture-probe` / `--kestrel-capture-probe-limit N`
- `--kestrel-maia-candidate-limit N`
- `--kestrel-confinement-tiebreak`
- `--kestrel-maia-value-tiebreak`
- `--kestrel-force-first-move d2d4` (opening experiment)
- `--kestrel-force-moves e2e4,f2f4` (forced White-move prefix)
- `--kestrel-oracle PATH` with `--kestrel-oracle-depth N`,
  `--kestrel-oracle-ms N`, `--kestrel-oracle-after N`, and
  `--kestrel-oracle-candidate`
- `--kestrel-leaf-engine PATH` (separate no-mate leaf evaluator)
- `--kestrel-model maia3-23m` (planner-only model change)
- `--kestrel-hash N` (search hash in MB)

The trap scan also exposes `--kestrel-trap-scan-depth`,
`--kestrel-trap-scan-ms`, `--kestrel-trap-scan-multipv`,
`--kestrel-trap-limit`, `--kestrel-trap-max-gap-cp`, and
`--kestrel-trap-min-gain-cp`. Weighted top-k and minimax are mutually exclusive.

A no-mate probe can be enabled with `--kestrel-probe-depth`,
`--kestrel-probe-after`, `--kestrel-probe-multipv`, and
`--kestrel-probe-max-mate`. It runs in a separate engine so the probe hash
cannot perturb the accepted search.

## Metric

`moves_to_mate` is the number of White moves in a won game. A loss, draw,
unfinished game, or error is not counted as a fast mate. The report also prints
the paired mean difference for seeds where both arms won.

## Result

See [`RESULTS.md`](RESULTS.md). The current accepted fixed-depth protocol, with
a fresh engine per game, 45/56 cp single-move windows at fullmoves 4/5, a 45 cp
window on fullmoves 7-8, a 103 cp window on fullmove 11, and a 55 cp late
threshold, totals **182 moves over the 12 fixed seeds** (mean **15.17**), with
12/12 wins. The older 18.58 wall-clock comparison was a small legacy sample and
is retained only as history, not as a rating claim.
