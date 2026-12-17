# Kestrel Mate (full Maia-aware mode)

`mate/` is the Python UCI front-end for the mate-distance objective and the
Maia-3 contributor. It launches the Kestrel C++ search engine. The Maia-3 code
is not embedded in the checked-in `kestrel-0.1.0-avx2.exe` binary; run
`mate/uci.py` to use the full Kestrel.

## What it does

For each move:

1. Kestrel searches a small MultiPV set.
2. Maia-3 predicts the modeled opponent's most likely reply to each candidate.
3. Kestrel evaluates the resulting position for a short time.
4. The candidate with the shortest forced mate wins; otherwise centipawns break
   the tie.

The opponent model is used only for planning. The actual opponent can be a
human, another engine, or Maia sampling moves.

## Requirements

- A Kestrel search engine: the built `engine/kestrel.exe` (or `engine/kestrel`),
  or the checked-in `bin/windows-x86_64/kestrel-0.1.0-avx2.exe`
- Python 3.11 or 3.12
- The external Maia-3 package and checkpoint

From the repository root, the quickest setup is:

```bash
python setup_full.py
```

Or install the Python part manually:

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r mate/requirements.txt
.venv/Scripts/python.exe -m maia3.cache --model maia3-5m --cache-dir .cache/hf
```

On Linux or macOS use `.venv/bin/python`. The first Maia-3 run also downloads
its checkpoint if it is missing. By default the checkpoint is cached in
`.cache/hf` inside this repository. Kestrel does not bundle the model, and the
model is not covered by this repository's MIT license; see
[`MAIA3.md`](MAIA3.md) for details.

## Run

```bash
.venv/Scripts/python.exe mate/uci.py --maia maia3-5m --device cpu
```

On Linux or macOS use `.venv/bin/python`. If `--engine` is omitted,
`mate/uci.py` checks `engine/kestrel.exe`, `engine/kestrel`, and then the
checked-in Windows binary. Pass `--engine PATH` to select a specific binary.

UCI options:

| Option | Default | Meaning |
| --- | --- | --- |
| `RootMs` | 500 | Kestrel MultiPV root budget (ignored when `RootDepth` is set) |
| `LeafMs` | 300 | Kestrel leaf evaluation budget (ignored when `LeafDepth` is set) |
| `RootDepth` | 0 | Fixed root depth; `0` uses `RootMs` |
| `LeafDepth` | 0 | Fixed leaf depth; `0` uses `LeafMs` |
| `DeepRootDepth` | 0 | Fixed deep root depth; `0` uses `RootDepth` |
| `MultiPV` | 4 | Candidate moves |
| `Threads` | 8 | Kestrel search threads |
| `Hash` | 1024 | Kestrel hash in MB |
| `Elo` | 1500 | Rating passed to Maia-3 |
| `ModelElo` | 0 | Separate Elo for the planner model; `0` uses `Elo` |
| `Deep` | false | Add one more our-move/Maia-reply pair before the leaf |
| `DeepMultiPV` | 1 | Next-move candidates in deep mode |
| `WeightedTopK` | 0 | Rank the one-ply base by the top-k Maia replies; `0` disables it |
| `MinimaxReplies` | false | Use the conditional top-2 reply minimax instead of the single reply |
| `PolicyScaledThreshold` | false | Divide the override gap requirement by the selected reply's policy |
| `PolicyConsistentOverride` | false | Keep root-best when the override's modeled reply is less likely than root-best's reply |
| `TrapOnlyOverride` | false | Keep only no-mate overrides whose modeled reply is less likely than root-best's reply |
| `SpeedToMate` | false | Add a king-zone/open-file bonus to non-mate centipawn scores |
| `PreferForcedMate` | false | Rank mate candidates by forcedness (Black choice points), then mate distance |
| `CheckCandidate` | false | Add legal checks outside the MultiPV set before ranking |
| `CheckLimit` | 8 | Maximum check candidates added |
| `CaptureCandidate` | false | Add legal captures outside the MultiPV set before ranking |
| `CaptureLimit` | 8 | Maximum capture candidates added |
| `CaptureProbe` | false | Search captures in a separate engine; take one only if it shows a forced mate |
| `CaptureProbeLimit` | 8 | Maximum captures checked by the isolated probe |
| `MaiaCandidateLimit` | 0 | Add this many top Maia White moves outside the MultiPV set; `0` disables it |
| `ConfinementTieBreak` | false | Within a small cp band, prefer the move that confines the Black king |
| `ConfinementGap` | 10 | Maximum cp gap for the confinement tie-break |
| `MaiaValueTieBreak` | false | Within a small cp band, prefer Maia's highest White win probability |
| `MaiaValueGap` | 20 | Maximum cp gap for the Maia-value tie-break |
| `ForceFirstMove` | — | Force a first move by UCI string, for opening experiments |
| `ForceMoves` | — | Comma-separated White-move prefix, e.g. `e2e4,f2f4` |
| `ProbeDepth` | 0 | Run a deeper root probe when no mate is visible; `0` disables it |
| `ProbeAfter` | 0 | First fullmove that may use the no-mate probe |
| `ProbeMultiPV` | 0 | Candidate width for the no-mate probe; `0` uses `MultiPV` |
| `ProbeMaxMate` | 0 | Maximum mate distance accepted from the probe; `0` accepts any |
| `TrapCandidate` | false | Inject one outside-MultiPV candidate whose likely Maia reply is a blunder |
| `TrapScanDepth` | 12 | Fixed depth for the trap candidate scan; `0` uses `TrapScanMs` |
| `TrapScanMs` | 100 | Time budget for the trap scan when `TrapScanDepth` is `0` |
| `TrapScanMultiPV` | 20 | Candidate width of the trap scan |
| `TrapLimit` | 10 | Maximum trap candidates screened |
| `TrapMaxGapCp` | 100 | Maximum root-score gap for a trap candidate |
| `TrapMinGainCp` | 100 | Required leaf lead over the best existing candidate |
| `OverrideMinCp` | 50 | Minimum leaf-centipawn gap required to override root-best when no forced mate is visible |
| `EarlyAfter` | 4 | First fullmove of the early override window |
| `EarlyBefore` | 4 | Last fullmove of the early override window |
| `EarlyOverrideMinCp` | 45 | Override threshold inside the early window |
| `MicroAfter` | 5 | First fullmove of the micro override window |
| `MicroBefore` | 5 | Last fullmove of the micro override window |
| `MicroOverrideMinCp` | 56 | Override threshold inside the micro window |
| `SixAfter` | 6 | First fullmove of the six window |
| `SixBefore` | 6 | Last fullmove of the six window |
| `SixOverrideMinCp` | 0 | Override threshold inside the six window; `0` disables it |
| `MidAfter` | 7 | First fullmove of the mid-game override window |
| `MidBefore` | 8 | Last fullmove of the mid-game override window |
| `MidOverrideMinCp` | 45 | Override threshold inside the mid-game window |
| `PrelateAfter` | 11 | First fullmove of the pre-late override window |
| `PrelateBefore` | 11 | Last fullmove of the pre-late override window |
| `PrelateOverrideMinCp` | 103 | Override threshold inside the pre-late window |
| `LateAfter` | 12 | Fullmove number where the late override threshold begins |
| `LateOverrideMinCp` | 55 | Override threshold from `LateAfter` onward |

The experiment modes above (`WeightedTopK`, `MinimaxReplies`,
`PolicyScaledThreshold`, `PolicyConsistentOverride`, `TrapOnlyOverride`,
`SpeedToMate`, `PreferForcedMate`, `CheckCandidate`, `CaptureCandidate`,
`CaptureProbe`, `MaiaCandidateLimit`, `ConfinementTieBreak`,
`MaiaValueTieBreak`, `ForceFirstMove`, `ForceMoves`, and `TrapCandidate`) are
disabled by default and are not part of the accepted 182-move configuration.
`PreferForcedMate` is only supported with the single-reply selector (not
`WeightedTopK` or `MinimaxReplies`). The no-mate probe is disabled by default and
uses a separate engine so it cannot change the main search hash.

`go movetime N` temporarily scales `RootMs` to `0.5N` and `LeafMs` to `0.3N`.

## Limit

The default mode is a one-ply opponent model. `Deep=true` adds a second
our-move/Maia-reply pair. The accepted fixed-depth 12-seed configuration totals
**182 moves** (mean **15.17**) against Maia-3 at 1500 Elo. That is a local
benchmark result, not a claim that the selector is stronger than every other
engine or time control. See [`../bench/RESULTS.md`](../bench/RESULTS.md) for the
exact result and settings.
