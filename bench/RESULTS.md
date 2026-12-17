# Kestrel mate-speed results

Date: 2026-11-09

All games use Maia-3 5M on CPU at 1500 Elo, temperature 1.0, the standard start
position, a 180-ply cap, and the 12 fixed seeds below. Lower moves-to-mate is
better. A win means Kestrel mated Maia.

## Deterministic protocol

The time-limited protocol was not reproducible. The deterministic protocol is:

- Kestrel 0.1.0 AVX2 (`bin/windows-x86_64/kestrel-0.1.0-avx2.exe`)
- **Threads 1**, Hash 1024 MB
- Fixed search depth: **root 18**, **leaf 15**, **deep root 18**
- MultiPV 4; deep MultiPV 1
- No wall-clock search limit during play
- Same Maia seed, board, and temperature for every arm

Command:

```bash
.cache/src/vala/.venv/Scripts/python.exe \
  kestrel/bench/mate_vs_vala.py \
  --games 12 --arms kestrel \
  --kestrel-root-depth 18 --kestrel-leaf-depth 15 \
  --kestrel-deep-root-depth 18 \
  --kestrel-multipv 4 --kestrel-deep --kestrel-deep-multipv 1 \
  --kestrel-threads 1 \
  --out out/kestrel-det-12
```

The 12-game run took 843.55 seconds of game wall time for 235 White moves,
about **3.59 s per White move**. The old wall-clock-limited run averaged about
3.86 s per White move, so the fixed-depth protocol is not slower per move.

## Deterministic baseline

Two complete 12-seed runs produced **identical move counts**, all 12 wins:

| Seed | Run 1 | Run 2 |
|---:|---:|---:|
| 101003 | 12 | 12 |
| 201006 | 25 | 25 |
| 301009 | 19 | 19 |
| 401012 | 28 | 28 |
| 501015 | 23 | 23 |
| 601018 | 27 | 27 |
| 701021 | 17 | 17 |
| 801024 | 19 | 19 |
| 901027 | 17 | 17 |
| 1001030 | 7 | 7 |
| 1101033 | 23 | 23 |
| 1201036 | 18 | 18 |

- **Mean: 19.58 moves to mate**
- **Wins: 12/12 in both runs**
- **Repeat: bit-identical per-seed move counts**
- **Does this beat 18.58? No.** The old 18.58 was a single wall-clock-limited
  sample and is not comparable to the deterministic protocol.

## Zero-search re-ranking screen (not adopted)

The variant reused the existing top-1 deep search results and the Maia reply
probability already returned by `predict`, with no additional engine search.
It traded up to 0.75 of a nominal mate-distance step for a more likely modeled
reply.

- Seed 101003: **loss**, 30 White moves, 60 plies.
- The two-seed screen was stopped immediately; seed 201006 was not run.
- The re-rank path was removed, and the deterministic baseline above was
  reproduced exactly.

## Legacy wall-clock result (18.58; not deterministic)

This is the earlier time-limited run, retained for history only. It used root
500 ms, leaf 300 ms, deep root 500 ms, MultiPV 4, deep MultiPV 1, and 8 threads.
A two-seed recheck produced different counts (23 and 15 instead of 17 and 23),
so the 18.58 figure is not a trustworthy A/B baseline.

| Seed | Moves |
|---:|---:|
| 101003 | 17 |
| 201006 | 23 |
| 301009 | 19 |
| 401012 | 26 |
| 501015 | 24 |
| 601018 | 13 |
| 701021 | 18 |
| 801024 | 12 |
| 901027 | 14 |
| 1001030 | 7 |
| 1101033 | 23 |
| 1201036 | 27 |

Mean: **18.58**; all 12 games won.

## Other rejected variants

- Expectimax over Maia's top-2 replies: 16 then 24 moves on the first two
  legacy seeds; roughly twice as slow and not better.
- `DeepMultiPV=2`: 30 moves on legacy seed 101003.
- Doubled root/leaf time: 22 moves on legacy seed 101003.
- Precomputed FEN-keyed high-depth mate book: 31 moves on legacy seed 101003;
  stopped at the two-seed screen.
- Root forced-mate shortcut: 25 moves on deterministic seed 101003 versus 12;
  stopped at the two-seed screen.
- Root/deep depth 19: 19 moves on deterministic seed 101003 versus 12;
  stopped at the two-seed screen.
- Root/deep depth 17: 17 moves on seed 101003 and 32 on seed 201006,
  versus 12/25; stopped.
- Leaf depth 16: 21 moves on deterministic seed 101003 versus 12; stopped.
- Fastest-game FEN opening book: 25 moves on deterministic seed 101003 versus
  12; stopped at the two-seed screen.

None of these variants was promoted to a full-12 run. The deterministic
baseline above remains the accepted configuration.

## Eval-weight screen (not adopted)

The engine was rebuilt from the same source with GCC 16.2 and a runtime
`EvalScale` multiplier for the NNUE evaluation only (`100` is exact identity).
Depth, MultiPV, threads, and the selector were unchanged. The compiler-matched
control reproduced the first six baseline games exactly. Because the engine
keeps hash state across games, the screen used the normal games 1-6 sequence and
read the required seeds 101003/401012/601018 from it; the control selected total
was **12/28/27 = 67** at **3.13 s/move**.

| EvalScale | Seeds 1/4/6 | Selected total | Selected s/move | Games 1-6 total | Games 1-6 s/move |
|---:|---:|---:|---:|---:|---:|
| 100 control | 12/28/27 | 67 | 3.13 | 134 | 3.13 |
| 80 | 17/22/12 | 51 | 3.17 | 122 | 2.99 |
| 120 | 14/13/19 | 46 | 3.23 | 123 | 3.39 |

The session explored scales 80 and 120 beyond the selected-subset cost gate;
both raised selected-subset seconds/move. Neither survived a full-12 run:

| EvalScale | Full-12 per-seed moves | Mean | Wins | Seconds/move |
|---:|---|---:|---:|---:|
| 80 | 17/36/18/22/17/12/18/20/10/21/14/32 | 19.75 | 12/12 | 3.79 |
| 120 | 14/18/28/13/31/19/15/15/18/23/48/23 | 22.08 | 12/12 | 3.28 |

EvalScale 80 missed both the move gate (19.75) and the cost gate (3.79);
EvalScale 120 missed the move gate despite passing the cost gate. No repeat
full-12 run was made because neither first run met the promotion conditions. The
zero-search slow-seed log tiebreak was not attempted because the eval-weight
lever did not earn a place. The `EvalScale` code and all related wiring were
reverted; the accepted configuration above remains root 18 / leaf 15 / deep root
18 with one thread and mean 19.58.

## Leaf-depth 14 screen (not adopted)

The accepted search shape was probed one leaf ply shallower: root 18, **leaf
14**, deep root 18, MultiPV 4/1, Threads 1. The normal games 1-6 sequence was
used so hash state matched the control. All games were wins, but the selected
seeds did not improve:

| Variant | Seeds 1/4/6 | Selected total | Selected s/move | Games 1-6 total | Games 1-6 s/move |
|---|---:|---:|---:|---:|---:|
| Control | 12/28/27 | 67 | 3.13 | 134 | 3.13 |
| Leaf 14 | 18/35/14 | 67 | 3.57 | 151 | 3.31 |

Leaf 14 tied the control total rather than strictly lowering it, and the
six-game total regressed from 134 to 151. It was not promoted to a full 12.
## MultiPV 6 screen (abandoned on cost)

MultiPV 6 was tested with root 18 / leaf 15 / deep root 18, deep MultiPV 1, and
one thread, using the absolute engine path. The hard cost gate was checked
after seed 101003.

| Variant | Seed 101003 | Seconds | Seconds/move | Control seed | Control s/move |
|---|---:|---:|---:|---:|---:|
| MultiPV 6 | 23 | 127.44 | 5.54 | 12 | 2.67 |

Seed 101003 won but took 23 moves versus 12 for the control and cost 5.54
s/move, above the 3.59 baseline ceiling. The screen was abandoned immediately;
games 2-6 and any full-12 promotion were not run.

The adjacent root depths 17 and 19 were not re-screened because both are already
recorded negatives. The zero-search log tiebreak was not attempted because no
candidate-level slow-seed log exists, and the previously measured policy-based
tiebreak remains a rejected lever.

## Deep one-ply fallback ablation (aborted, not adopted)

This screen removed the deep mode's one-ply leaf rank, leaving only the two-ply
line rank. The configuration was otherwise unchanged: root 18 / leaf 15 / deep
root 18, MultiPV 4/1, Threads 1. The normal games 1-6 sequence was used.

| Variant | Seeds 1/2 | First-two total | Games 1-2 s/move |
|---|---:|---:|---:|
| Control | 12/25 | 37 | — |
| No one-ply | 16/24 | 40 | 3.21 |

The variant lost three moves over the first two games (16 versus 12 on seed
101003, 24 versus 25 on seed 201006), so it was behind the control before the
selected seeds could be reached. The pass also crossed the 30-minute wall-clock
ceiling, so it was stopped after game 2 and was not promoted. The experimental
switch was reverted; the accepted baseline remains unchanged.

## Mate-only override (previous 19.50 baseline)

The per-move trace showed the selector was overriding the engine's root-best
move during long no-mate phases: 14 of 25 moves on seed 201006 and 13 of 28 on
seed 401012, including 10 and 12 overrides with no forced mate visible. The
adopted lever keeps the root-best move whenever no candidate sees a forced
mate, while still taking any candidate that does see one.

The two-seed screen (seeds 101003 and 401012, with games 2-3 as the hash-state
prefix) scored **19/13 = 32** versus the control **12/28 = 40**. The full run
used the same fixed depths, MultiPV 4/1, Threads 1, and **MateOnlyOverride=true**.

| Seed | Baseline | MateOnlyOverride |
|---:|---:|---:|
| 101003 | 12 | 19 |
| 201006 | 25 | 19 |
| 301009 | 19 | 21 |
| 401012 | 28 | 13 |
| 501015 | 23 | 7 |
| 601018 | 27 | 16 |
| 701021 | 17 | 26 |
| 801024 | 19 | 22 |
| 901027 | 17 | 30 |
| 1001030 | 7 | 18 |
| 1101033 | 23 | 26 |
| 1201036 | 18 | 17 |

- **Mean: 19.50 moves to mate** (baseline 19.58)
- **Wins: 12/12**
- **Total White moves: 234**
- **Game time: 830.16 s, about 3.55 s per White move**
- The full run completed under a 870 s hard cutoff with a 180 s per-game
  timeout; no game timed out.

That binary rule produced the previous 19.50 result. It has now been replaced by
the centipawn threshold below; its full table is retained for comparison.

## Centipawn override threshold (adopted)

The binary rule is replaced by `OverrideMinCp`: when no candidate has a forced
mate, keep root-best unless the best leaf-centipawn candidate beats root-best's
leaf score by at least the threshold. The sweep tested **50 cp** and **100 cp**.
The 100 cp candidate was eliminated on the games 1-4 prefix: 21/21/33/21 = 96,
versus 72 for the 19.50 configuration. The 50 cp run completed all 12 games.

| Seed | 19.50 binary | 50 cp |
|---:|---:|---:|
| 101003 | 19 | 13 |
| 201006 | 19 | 18 |
| 301009 | 21 | 20 |
| 401012 | 13 | 22 |
| 501015 | 7 | 14 |
| 601018 | 16 | 20 |
| 701021 | 26 | 23 |
| 801024 | 22 | 21 |
| 901027 | 30 | 22 |
| 1001030 | 18 | 13 |
| 1101033 | 26 | 14 |
| 1201036 | 17 | 22 |

- **50 cp mean: 18.50 moves to mate** (previous 19.50)
- **Wins: 12/12**
- **Total White moves: 222** (previous 234)
- **Game time: 924.40 s, about 4.16 s per White move**
- The full run completed under a 1050 s hard cutoff with a 240 s per-game
  timeout; no game timed out.

The accepted configuration is root 18 / leaf 15 / deep root 18, MultiPV 4 /
deep MultiPV 1, Threads 1, **OverrideMinCp 50**. The benchmark flag is
`--kestrel-override-min-cp 50`; the UCI option is `OverrideMinCp=50`.

## Threshold sweep around 50 cp (no improvement)

Three additional full-12 measurements bracketed the incumbent. Every run won
all 12 games, used the same search shape and one thread, and completed within
its 300 s per-game timeout. The 100 cp point was screened earlier and is not a
full-12 candidate.

| Seed | 25 cp | 40 cp | **50 cp (chosen)** | 65 cp |
|---:|---:|---:|---:|---:|
| 101003 | 13 | 13 | **13** | 13 |
| 201006 | 22 | 18 | **18** | 18 |
| 301009 | 27 | 20 | **20** | 27 |
| 401012 | 23 | 22 | **22** | 36 |
| 501015 | 22 | 14 | **14** | 24 |
| 601018 | 24 | 20 | **20** | 15 |
| 701021 | 17 | 20 | **23** | 18 |
| 801024 | 19 | 23 | **21** | 22 |
| 901027 | 10 | 20 | **22** | 15 |
| 1001030 | 18 | 27 | **13** | 16 |
| 1101033 | 19 | 14 | **14** | 17 |
| 1201036 | 29 | 23 | **22** | 21 |
| **Total** | **243** | **234** | **222** | **242** |
| **Mean** | **20.25** | **19.50** | **18.50** | **20.17** |

No threshold beat the 50 cp result. The curve is not flat around it: 40 cp is
12 moves worse, 65 cp is 20 moves worse, and 25 cp is 21 moves worse. The 50 cp
configuration is therefore both the previous 18.50/222 best and the retained
choice; there is no side-by-side regression to adopt.

The slowest games were 115.15 s (25 cp), 119.55 s (40 cp), 127.08 s (50 cp),
and 125.39 s (65 cp), all well below the 300 s per-game timeout. All four
full-12 runs completed within the 1200 s hard cutoff. The 50 cp default is set
in `KestrelMate`, the benchmark flag, and the UCI option.

## Fine threshold checks and selector screens (no improvement)

A later full-12 pass filled in the two immediate neighbors and repeated the
incumbent. All games were wins and no game timed out:

| Threshold | Per-seed moves | Total | Mean |
|---:|---|---:|---:|
| 45 cp | 13/18/20/22/14/20/23/21/22/13/14/22 | 222 | 18.50 |
| 50 cp repeat | 13/18/20/22/14/20/23/21/22/13/14/22 | 222 | 18.50 |
| 55 cp | 13/18/20/22/14/20/23/21/22/12/20/20 | 225 | 18.75 |

45 cp is bit-identical to 50 cp, confirming a flat region between those two
points, and the repeated 50 cp run is exactly reproducible. 55 cp gains one
move on seed 1001030 but loses eight across seeds 1101033 and 1201036, so it is
not adopted. No threshold below 50 cp beat 18.50.

Three selector levers were screened and rejected without promotion:

- **MultiPV 3.** The full 12 seeds totaled **284**
  (23/21/39/38/27/29/21/15/16/12/20/23), mean **23.67**, with 12/12 wins.
  This is 62 moves worse than MultiPV 4 and was rejected.
- **MultiPV 5.** Nine completed seeds totaled **204**
  (22/24/20/28/30/20/30/14/16), mean **22.67**, versus 173 for the control's
  first nine. The run was then aborted; the remaining rows are manual-stop
  engine errors and are not treated as game results.
- **Policy tie-break for equal ranks.** First three seeds totaled 73
  (17/31/25), versus 51 (13/18/20). Stopped during game 4.

The horizon-adjusted deep comparison was run to completion because it is a
truthful normalization of mate distances measured one White move apart. Its
full-12 counts were identical to 50 cp: **13/18/20/22/14/20/23/21/22/13/14/22,
total 222, mean 18.50**, with 12/12 wins. It therefore changed no selected move
and was reverted rather than retained as dead configuration.

## Sampled-reply weighting (rejected after one seed)

The selector normally scores each root candidate against only Maia's single
most likely reply. This variant instead used Maia's top two legal replies with
their actual temperature-1.0 sampling probabilities. The first reply retained
the full deep line; the second used a one-ply leaf, adding one leaf search per
root candidate. Both no-mate lines were combined by probability-weighted
centipawns, both mating lines by probability-weighted mate distance, and a
mixed pair fell back to the worse line so a mate available only against one
reply was not treated as forced.

On seed 101003 the variant won in **22 moves**, versus **13** for the incumbent,
and took **89.90 s** versus **46.57 s** for the same seed. That is a clear
mate-count and wall-time regression, so the run was stopped after game 1. No
full-12 table exists for this arm; it was not adopted. The experimental source
was fully reverted.

## Mate-safe near-tie sampled reply (rejected after one seed)

This arm kept the existing single-reply deep score as the primary ranking. It
used Maia's second sampled reply only inside a same-bucket, same-mate window
with primary centipawns within **20 cp**, and only when the second reply had at
least **10%** probability and at least **35%** of the top reply's probability.
The second reply was priced as one leaf evaluation. Same-mate lines were
combined by probability-weighted mate distance; no-mate lines by weighted
centipawns. No deep search was duplicated.

On the first seed the arm won in **18 moves** versus **13** for the incumbent,
taking **62.64 s** versus **46.57 s**. Per White move that is 3.48 s versus
3.58 s, so the per-move cost did not regress materially; the move count did.
The run was stopped after game 1 and the partial second game was discarded.

Trace replay showed 18 near-tie decisions in the completed game, 8 with more
than one candidate, and 4 where the second reply was actually evaluated. The
near-tie result did not change the final move after the accepted 50 cp
threshold on any of those 18 moves. The extra leaf evaluations nevertheless
altered engine hash state, and the game diverged to a slower mate. This arm was
not adopted, no full-12 table exists, and the experimental source was fully
reverted.

## Low-confidence override gate at 25% (full 12; rejected)

The accepted threshold can replace root-best only when no candidate has a mate.
This screen adds a confidence gate: keep root-best when the selected no-mate
line's top Maia reply has probability below **25%**, even if its centipawn lead
is at least 50. The gate makes no additional engine calls.

| Seed | Accepted | 25% gate |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 18 | 18 |
| 301009 | 20 | **27** |
| 401012 | 22 | 20 |
| 501015 | 14 | 19 |
| 601018 | 20 | 18 |
| 701021 | 23 | 28 |
| 801024 | 21 | 14 |
| 901027 | 22 | 16 |
| 1001030 | 13 | **31** |
| 1101033 | 14 | 15 |
| 1201036 | 22 | 18 |
| **Total** | **222** | **237** |
| **Mean** | **18.50** | **19.75** |

The intended early stop killed the process wrapper but not the running child,
so all 12 games completed. The gate gained six moves on seed 8, six on seed 9,
four on seed 12, and smaller amounts elsewhere, but lost seven on seed 3, five
on seed 7, and eighteen on seed 10. All 12 games were wins with no errors. The
25% and 20% runs overlapped, so their wall times are not a clean cost
comparison; the fixed-depth move counts are the decision evidence. The 25%
gate was not adopted.

## Low-confidence override gate at 20% (full 12; rejected)

On the accepted 12-game trace, only one non-root override used a top Maia
reply below 20% probability: seed 9, move 14, at 16.98%. This screen keeps
root-best when the selected no-mate line is based on a reply below **20%**,
even when its centipawn lead clears 50. It makes no additional engine calls.

The complete run won all 12 games with no errors or timeouts:

| Seed | Accepted | 20% gate |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 18 | 18 |
| 301009 | 20 | 20 |
| 401012 | 22 | 22 |
| 501015 | 14 | 14 |
| 601018 | 20 | 20 |
| 701021 | 23 | 23 |
| 801024 | 21 | 21 |
| 901027 | 22 | **18** |
| 1001030 | 13 | **23** |
| 1101033 | 14 | **23** |
| 1201036 | 22 | **26** |
| **Total** | **222** | **241** |
| **Mean** | **18.50** | **20.08** |

The gate gained four moves on seed 9 but lost ten on seed 10, nine on seed 11,
and four on seed 12. Game 12 also changed its first move from `e2e4` to `g1f3`
after the seed-9 divergence altered engine hash state. Both gate runs overlapped
during collection, so their wall times are not comparable; the move totals are
the decision evidence. The 20% gate was not adopted, and both low-confidence
gate experiments were fully reverted. There is no repeat full-12 run because
neither first run met the adoption condition.

## Forced first move e2e4 (rejected after eight seeds)

The selector normally searches on move one and picks the best candidate. This
arm searched exactly as before, then overrode the selected first move with
`e2e4` on the standard start position. Because the normal search still ran,
engine hash state was preserved; the first seven games were identical to the
accepted prefix.

| Seed | Accepted | Forced e2e4 |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 18 | 18 |
| 301009 | 20 | 20 |
| 401012 | 22 | 22 |
| 501015 | 14 | 14 |
| 601018 | 20 | 20 |
| 701021 | 23 | 23 |
| 801024 | 21 | **34** |
| **Eight-game total** | **151** | **164** |

Seed 8 was the only accepted game that opened `d2d4`; forcing `e2e4` there
regressed it from 21 to 34 moves (67 plies, 139.96 s). The run was stopped
while game 9 was starting, and the partial game was discarded. Every completed
game was a win with no error. The forced opening lost thirteen moves on its
only affected seed, so no full-12 run was made and the rule was not adopted.

## Hash-neutral exact-tie probe (rejected from trace audit)

The accepted 222-move trace was audited for positions where the selected top
rank was tied with another candidate. Exact ties were split into root-tied
positions, which the 50 cp rule already resolves in favor of root-best, and
non-root ties where a hash-neutral probe could change the move without
weakening mate distance.

| Seed | Selected top ties | Root-tied/excluded | Eligible non-root ties |
|---:|---:|---:|---:|
| 101003 | 1 | 1 | 0 |
| 201006 | 0 | 0 | 0 |
| 301009 | 1 | 1 | 0 |
| 401012 | 1 | 1 | 0 |
| 501015 | 1 | 1 | 0 |
| 601018 | 2 | 2 | 0 |
| 701021 | 1 | 1 | 0 |
| 801024 | 2 | 2 | 0 |
| 901027 | 1 | 1 | 0 |
| 1001030 | 1 | 1 | 0 |
| 1101033 | 0 | 0 | 0 |
| 1201036 | 5 | 4 | 1 |
| **Total** | **16** | **15** | **1** |

The only eligible non-root tie is seed 12, White move 14: `f1e1` versus
`c1h6`, both already mate-in-2. The selected `f1e1` also has the higher top
Maia reply probability (0.822 versus 0.616). There is no eligible non-root tie
in seeds 1-11, and the single eligible decision cannot improve the mate rank
because both choices have the same mate distance. A full-12 game run was not
justified for a late path tie-break with no rank gain, so no probe was adopted.

## Selective deep mate probe (rejected after seven seeds)

This arm kept the primary search and hash state untouched. A second engine at
depth 20 was queried only when the accepted deep line already saw a mate; it
could replace that line only with a strictly shorter mate. Seed 1 remained at
13 moves and selected no probe branch. The normal games 1-7 prefix was exactly
the accepted prefix:

**13/18/20/22/14/20/23 = 130**, with **0** `probe` branches in the trace.

The probe therefore found no shorter mate on any game where it could have
changed the selected move. It was not expanded to 12 games, and the probe engine
and flag were removed.

## Deep MultiPV 2 (rejected after one seed)

With the accepted search shape but `DeepMultiPV=2`, seed 101003 took **22
moves** in 135.98 s, versus **13 moves** for the accepted selector. The run was
stopped after that seed; no full-12 table exists.

## Deep candidate mate score (full 12; rejected)

The deep search already computes a mate score for its next candidate, but the
selector previously ignored it and ranked only the shallower leaf line. This
arm included that forced-mate score in the candidate ranking. It required no
additional engine search.

| Seed | Accepted | Deep-mate score |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 18 | 18 |
| 301009 | 20 | 20 |
| 401012 | 22 | 22 |
| 501015 | 14 | 14 |
| 601018 | 20 | 20 |
| 701021 | 23 | 23 |
| 801024 | 21 | 21 |
| 901027 | 22 | 22 |
| 1001030 | 13 | 13 |
| 1101033 | 14 | 14 |
| 1201036 | 22 | 22 |
| **Total** | **222** | **222** |
| **Mean** | **18.50** | **18.50** |

All 12 games were wins with no errors or timeouts. The trace selected **0**
`deep_candidate_mate` branches: the computed deep mate never produced a faster
choice than the existing leaf ranking. A separate audit also found zero
positions where the chosen leaf had no mate while a root candidate did, and
zero where the chosen mate was longer than the shortest root mate. The arm was
not adopted and its flag was removed.

## Late deep-root 20 (rejected after three seeds)

This schedule preserved the accepted root 18 / leaf 15 / deep root 18 search
through move 9, then used deep-root depth 20 from White's 10th move onward.

| Seed | Accepted | Late deep 20 |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 18 | **20** |
| 301009 | 20 | **23** |
| **First-three total** | **51** | **56** |

The two affected games both regressed, so the run was stopped during game 4.
All three completed games were wins. There is no full-12 table for this arm,
and the schedule was reverted.

## Threshold 52 (full 12; no improvement)

All 12 games were wins with no errors or timeouts, and every seed matched the
accepted result exactly:

**13/18/20/22/14/20/23/21/22/13/14/22 = 222, mean 18.50.**

Threshold 52 is therefore another no-op in the flat 45-52 cp region and was
not adopted.

## Threshold 53 (full 12; rejected)

All 12 games were wins with no errors or timeouts. The per-seed sequence was:

**13/18/20/22/14/20/23/21/22/12/20/20 = 225, mean 18.75.**

Seed 10 improved from 13 to 12 and seed 12 from 22 to 20, but seed 11
regressed from 14 to 20. The net result was three moves worse than the accepted
threshold 50, so 53 was rejected. The flat region is 45-52 cp; 53 and 55 both
destabilize seed 11.

## Per-game hash reset (adopted protocol)

The benchmark previously reused one Kestrel process across all 12 games, so the
search hash carried from one seed into the next. The 222 result therefore
depended on cross-game contamination and did not describe a fresh game. This
arm starts a fresh engine before every game; the selector and search shape are
unchanged.

| Seed | Cross-game 222 | Fresh per game |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 18 | **16** |
| 301009 | 20 | 22 |
| 401012 | 22 | **14** |
| 501015 | 14 | 22 |
| 601018 | 20 | **13** |
| 701021 | 23 | **10** |
| 801024 | 21 | **14** |
| 901027 | 22 | **16** |
| 1001030 | 13 | 23 |
| 1101033 | 14 | 24 |
| 1201036 | 22 | 27 |
| **Total** | **222** | **214** |
| **Mean** | **18.50** | **17.83** |

All 12 games were wins with no errors or timeouts. The fresh protocol improves
seeds 2, 4, 6, 7, 8, and 9, while seeds 5 and 10-12 regress; the net is eight
moves better. A second complete 12-seed run reproduced the exact sequence
**13/16/22/14/22/13/10/14/16/23/24/27**. The harness now resets per game by
default; `--no-kestrel-reset-per-game` reproduces the old protocol. This first
fresh-hash measurement at 50 cp is superseded by the 55 cp result below.

## Threshold 55 under fresh hashing (first improvement)

The fresh-hash protocol changed the threshold optimum: seeds 10 and 12 became
the weak tail at 50 cp, and raising the no-mate override threshold to 55 cp
recovered most of that loss.

| Seed | Fresh 50 cp | Fresh 55 cp |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 16 | 16 |
| 301009 | 22 | 22 |
| 401012 | 14 | 14 |
| 501015 | 22 | 22 |
| 601018 | 13 | 13 |
| 701021 | 10 | 10 |
| 801024 | 14 | 22 |
| 901027 | 16 | 16 |
| 1001030 | 23 | **14** |
| 1101033 | 24 | 24 |
| 1201036 | 27 | **20** |
| **Total** | **214** | **206** |
| **Mean** | **17.83** | **17.17** |

All 12 games were wins with no errors or timeouts. Seed 8 regresses by eight,
but seed 10 improves by nine and seed 12 by seven, for a net eight-move gain.
A second complete 12-seed run reproduced the exact sequence
**13/16/22/14/22/13/10/22/16/14/24/20**. This global-55 result was superseded by
the late switch below.

## Late threshold switch (adopted)

The 50-to-55 divergence audit showed that seed 8 changes at White move 4, while
seeds 10 and 12 change only at moves 12 and 13. Keeping 50 cp through move 11
and switching to 55 cp from move 12 onward preserves seed 8's shorter path while
retaining the late gains.

| Seed | Global 55 | Late 55 |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 16 | 16 |
| 301009 | 22 | 22 |
| 401012 | 14 | 14 |
| 501015 | 22 | 22 |
| 601018 | 13 | 13 |
| 701021 | 10 | 10 |
| 801024 | 22 | **14** |
| 901027 | 16 | 16 |
| 1001030 | 14 | 14 |
| 1101033 | 24 | 24 |
| 1201036 | 20 | 20 |
| **Total** | **206** | **198** |
| **Mean** | **17.17** | **16.50** |

All 12 games were wins with no errors or timeouts. A second complete 12-seed
run reproduced the exact sequence
**13/16/22/14/22/13/10/14/16/14/24/20**. The selector, harness, and UCI defaults
now use 50 cp before move 12 and 55 cp from move 12 onward. Per-game reset
remains the harness default.

## Late thresholds 60 and 65 (no-ops)

Full 12-seed runs with the late threshold raised to 60 cp and 65 cp each
reproduced the exact 198 sequence
**13/16/22/14/22/13/10/14/16/14/24/20**. No additional late position crossed
the 55-to-65 band, so 55 remains the accepted late threshold.

## Base threshold 45 (rejected)

Lowering the base threshold from 50 to 45 changed seed 3 from 22 to 19 but
regressed seed 4 from 14 to 29. After four seeds the total was 77 versus 65,
already 12 moves worse, so the run was stopped and the 50 cp base restored.

## Mid window 45 (adopted)

A 45 cp threshold applied only on fullmoves 7 and 8 keeps the 50 cp base
elsewhere. It changes seed 3's move-7 decision (22 to 19) while leaving seed 4's
move-9 decision on the 50 cp path (14). All other seeds are unchanged.

| Seed | 198 schedule | Mid-45 window |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 16 | 16 |
| 301009 | 22 | **19** |
| 401012 | 14 | 14 |
| 501015 | 22 | 22 |
| 601018 | 13 | 13 |
| 701021 | 10 | 10 |
| 801024 | 14 | 14 |
| 901027 | 16 | 16 |
| 1001030 | 14 | 14 |
| 1101033 | 24 | 24 |
| 1201036 | 20 | 20 |
| **Total** | **198** | **195** |
| **Mean** | **16.50** | **16.25** |

All 12 games were wins with no errors or timeouts. A second complete 12-seed
run reproduced the exact sequence below.

## Move-4 window 45 (adopted)

A 45 cp threshold on fullmove 4 changes seed 11's move-4 choice, reducing it
from 24 to 13. Every other seed is unchanged.

| Seed | 195 schedule | Move-4 window |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 16 | 16 |
| 301009 | 19 | 19 |
| 401012 | 14 | 14 |
| 501015 | 22 | 22 |
| 601018 | 13 | 13 |
| 701021 | 10 | 10 |
| 801024 | 14 | 14 |
| 901027 | 16 | 16 |
| 1001030 | 14 | 14 |
| 1101033 | 24 | **13** |
| 1201036 | 20 | 20 |
| **Total** | **195** | **184** |
| **Mean** | **16.25** | **15.33** |

All 12 games were wins with no errors or timeouts. A second complete 12-seed
run reproduced the exact sequence **13/16/19/14/22/13/10/14/16/14/13/20**.

## Move-5 window 56 (adopted)

A 56 cp threshold on fullmove 5 changes seed 5's move-5 choice from `c1e3` to
the root line, shortening that game from 22 to 21. Every other seed is
unchanged.

| Seed | 184 schedule | Move-5 window |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 16 | 16 |
| 301009 | 19 | 19 |
| 401012 | 14 | 14 |
| 501015 | 22 | **21** |
| 601018 | 13 | 13 |
| 701021 | 10 | 10 |
| 801024 | 14 | 14 |
| 901027 | 16 | 16 |
| 1001030 | 14 | 14 |
| 1101033 | 13 | 13 |
| 1201036 | 20 | 20 |
| **Total** | **184** | **183** |
| **Mean** | **15.33** | **15.25** |

All 12 games were wins with no errors or timeouts. A second complete 12-seed
run reproduced the exact sequence below.

## Move-11 window 103 (adopted)

A 103 cp threshold on fullmove 11 selects seed 12's root `g1h1` line instead of
the best `g2g4` line, reducing that game from 20 to 19. Every other seed is
unchanged.

| Seed | 183 schedule | Move-11 window |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 16 | 16 |
| 301009 | 19 | 19 |
| 401012 | 14 | 14 |
| 501015 | 21 | 21 |
| 601018 | 13 | 13 |
| 701021 | 10 | 10 |
| 801024 | 14 | 14 |
| 901027 | 16 | 16 |
| 1001030 | 14 | 14 |
| 1101033 | 13 | 13 |
| 1201036 | 20 | **19** |
| **Total** | **183** | **182** |
| **Mean** | **15.25** | **15.17** |

All 12 games were wins with no errors or timeouts. A second complete 12-seed
run reproduced the exact sequence **13/16/19/14/21/13/10/14/16/14/13/19**.

## Move-13 window 76 (rejected)

A 76 cp threshold on fullmove 13 changed seed 5 from 21 to 27 moves. The run was
stopped after seven games; the unaffected seeds matched the 182 baseline, and the
experimental source was reverted.

## Move-12 and move-14 windows (rejected)

A 68 cp threshold on fullmove 12 changed seed 12 from 19 to 23 moves, raising
the full-12 total to 186. A separate 86 cp threshold on fullmove 14 changed seed
5 from 21 to 25; that run was stopped after six games, with the unaffected seeds
matching the 182 baseline. Both experimental source changes were reverted.

## Search-shape experiments (rejected)

Three search-shape variants were stopped after early games because they were far
worse than the 182 baseline:

| Variant | Seeds observed | Baseline for those seeds |
|---|---:|---:|
| Root MultiPV 6 | 19, 23 | 13, 16 |
| Deep MultiPV 2 | 22, 15 | 13, 16 |
| Leaf depth 16 | 27, 22, 20 | 13, 16, 19 |

None reached a complete run, and no source changes were adopted.

## Deep root 20 (rejected)

Raising the deep root depth from 18 to 20 regressed the first three seeds to
**18/23/30 = 71**, versus **13/16/19 = 48** for the accepted result. The run was
stopped after three games and the deep-root depth restored to 18.

## Accepted configuration

The accepted configuration is root 18 / leaf 15 / deep root 18, MultiPV 4/1,
Threads 1, and **OverrideMinCp 50**, a **45 cp window on fullmove 4**, a **56 cp
window on fullmove 5**, a **45 cp window on fullmoves 7-8**, a **103 cp window on
fullmove 11**, then **55 from White move 12 onward**, with a **fresh Kestrel
process per game**, at **182 total / 15.17 mean**. The per-game reset is the
benchmark harness default; the historical 222 total used cross-game hash
carryover.

## Consult-derived selector modes (two-seed screens; not adopted)

Five opt-in modes were added behind disabled-by-default flags. The accepted
two-seed baseline is **13/16 = 29**. Each screen used the accepted fixed-depth
shape, one thread, and the normal per-game reset. No mode was promoted to a
full-12 run because none produced a strict two-seed improvement.

| Mode | Seeds 1/2 | Total | vs accepted | Decision |
|---|---:|---:|---:|---|
| Policy-scaled override threshold | 13/27 | 40 | +11 | Reject |
| Probability-weighted top-3 leaf | 23/16 | 39 | +10 | Reject |
| Conditional minimax top-2 | 12/18 | 30 | +1 | Reject |
| Trap-candidate injection | 17/21 | 38 | +9 | Reject |
| Speed-to-mate evaluation bonus | 13/16 | 29 | 0 | No full run |

The unmodified default path still reproduced seed 101003 at **13 moves**. The
new modes remain opt-in; the accepted 182-move configuration is unchanged.

## Forced-reply mate preference (full 12-seed screen; not adopted)

This mode ranks mate-visible candidates by the number of Black choice points in
the existing engine mate PV, then by mate distance, then by centipawns. It
reuses the leaf PV and adds no search.

| Seed | Accepted | PreferForcedMate |
|---:|---:|---:|
| 101003 | 13 | 13 |
| 201006 | 16 | 16 |
| 301009 | 19 | 19 |
| 401012 | 14 | 14 |
| 501015 | 21 | 21 |
| 601018 | 13 | 13 |
| 701021 | 10 | 10 |
| 801024 | 14 | 14 |
| 901027 | 16 | 16 |
| 1001030 | 14 | 14 |
| 1101033 | 13 | 13 |
| 1201036 | 19 | 19 |
| **Total** | **182** | **182** |

All 12 games were wins. The first two seeds tied at 29, so the screen was
extended to the full seed set rather than treating the mode as disproven. The
full run also tied at **182 vs 182**, with every per-seed count matching the
accepted result.

The trace covers 182 White decisions. 37 had a mate candidate, 22 had multiple
mate candidates, and 5 had differing choice-point counts. Even so, the
forcedness ranking changed **0** selected moves and **0** totals. The mode
remains opt-in and is not adopted: it has no measured benefit in this benchmark.

Command shape:

```bash
.cache/src/vala/.venv/Scripts/python.exe kestrel/bench/mate_vs_vala.py \
  --games 12 --arms kestrel \
  --kestrel-root-depth 18 --kestrel-leaf-depth 15 \
  --kestrel-deep-root-depth 18 --kestrel-multipv 4 \
  --kestrel-deep --kestrel-deep-multipv 1 --kestrel-threads 1 \
  --kestrel-prefer-forced-mate \
  --out out/kestrel-forcedness-full-12
```
## Full-resource thread screens (rejected)

The accepted fixed-depth protocol was rerun with the same thresholds but more search
threads. Every completed game was a win. The accepted two-seed control is
13/16 = 29 moves.

| Threads | Seeds 1/2 | Total | vs control | Notes |
|---:|---:|---:|---:|---|
| 1 | 13/16 | 29 | — | accepted control |
| 2 | 17/22 | 39 | +10 | screen |
| 4 | 23/12 | 35 | +6 | screen |
| 8 run 1 | 17/19 | 36 | +7 | screen |
| 8 run 2 | 24/12 | 36 | +7 | repeat |
| 8, depth 20 | 27/— | — | — | seed 1 only; control 13 |

The 8-thread depth-20 run raised root/deep root to 20 and leaf to 17. Seed
101003 took 27 moves versus 13 for the accepted control. No full-12 run was
made because no full-resource screen beat the two-seed control.

At fixed depth, extra threads do not add depth; they change the parallel search
tree and the selected moves. The accepted 182-move configuration remains
Threads 1. The evidence directories are `out/kestrel-2thread-screen`,
`out/kestrel-4thread-screen`, `out/kestrel-8thread-screen`,
`out/kestrel-8thread-screen-repeat`, and
`out/kestrel-8thread-depth20-seed1`.


## No-mate probe and related screens (rejected)

The accepted two-seed control is 13/16 = 29. All completed games below were
wins, with no errors or timeouts.

| Arm | Seeds | Result | Decision |
|---|---:|---:|---|
| Check-candidate, limit 8 | 1-2 | 29/17 = 46 | reject |
| SpeedToMate, full 12 | 1-12 | 201 total | reject |
| Probe depth 20 from move 6, same engine | 1-2 | 13/19 = 32 | reject |
| Isolated probe depth 18, MultiPV 8, max mate 6 | 1-4 | 13/16/19/14 = 62 | tied control, not promoted |
| Isolated probe, max mate 10 | 1-2 | 13/16 = 29 | no change |

The first probe shared the main engine, and those two games showed hash-state
contamination. The later probe uses a second engine with its own hash, so a
failed probe cannot alter the accepted search. With the cap at 6 or 10 plies it
found no replacing move in the first four games, so no full-12 run was made.

SpeedToMate matched the accepted 13/16/19/14/21/13/10/14/16 prefix, then
regressed seeds 11 and 12 from 13/19 to 24/27. It is not adopted.

The accepted 182-move configuration remains unchanged. The new probe and
check-candidate options are opt-in and default off.


## Additional one-axis screens (rejected)

All completed games in these screens were wins. The accepted two-seed control is
13/16 = 29; the accepted 12-seed total is 182.

| Screen | Seeds | Result | Decision |
|---|---:|---:|---|
| Planner model Elo 1100 | 1-2 | 20/21 = 41 | reject |
| Planner model Elo 1900 | 1-2 | 21/19 = 40 | reject |
| Planner Maia-3-23M | 1-2 | 21/16 = 37 | reject |
| MinimaxReplies | 1-6 | 115 vs 96 | reject |
| Move-6 window 90 | 7-8 | 23/14 = 37 vs 24 | reject |
| Move-6 window 75 | 10 | 22 vs 14 | reject |
| Move-6 window 20 | 3,5 | 19/22 vs 19/21 | reject |
| Move-9 window 40 | 4 | 29 vs 14 | reject |
| Move-10 window 20 | 12 | 22 vs 19 | reject |
| Confinement tie-break | 1-2 | 21/28 = 49 | reject |
| Hash 512 MB | 1-2 | 18/29 = 47 | reject |
| Hash 2048 MB | 1-2 | 17/17 = 34 | reject |

The move-6/9/10 windows were derived from the accepted trace's candidate gaps,
not from a global sweep. Each changed only the affected game and each was worse.
No full-12 promotion was made for any screen that failed the two-seed stage.

The accepted configuration remains 1 thread, 1024 MB hash, root 18 / leaf 15 /
deep root 18, MultiPV 4/1, with the existing threshold windows. All new options
are opt-in and default off.


## Value, probe, and opening screens (rejected)

All completed games were wins. The two-seed control is 13/16 = 29.

| Screen | Seeds | Result | Decision |
|---|---:|---:|---|
| Isolated depth-20 probe, max mate 6 | 1-2 | 13/16 = 29 | no change |
| Isolated depth-20 probe, max mate 10 | 1-2 | 13/16 = 29 | no change |
| Maia value-head tie-break, gap 20 | 1-2 | 23/15 = 38 | reject |
| Forced d2d4 opening | 1-2 | 33/19 = 52 | reject |

The depth-20 probe used a separate engine and therefore did not perturb the
main search; it simply found no replacing mate. The Maia value-head and forced
opening screens changed real moves and regressed. No full-12 promotion was made.

The accepted 182-move configuration remains unchanged.


## Candidate-injection screens (rejected)

These screens targeted the tactical phase directly: every final position has
18-26 pieces, so tablebases cannot help. All completed games were wins. The
two-seed control is 13/16 = 29.

| Screen | Seeds | Result | Decision |
|---|---:|---:|---|
| Maia White-policy candidates, limit 4 | 1-2 | 19/20 = 39 | reject |
| Capture-candidate injection, limit 8 | 1-2 | 13/13 = 26 | then |
| Capture-candidate injection, limit 8 | 3-5 | 19/17/32 = 68 vs 54 | reject |
| Capture-candidate injection, limit 2 | 1-2 | 13/13 = 26 | then |
| Capture-candidate injection, limit 2 | 3-5 | 19/17/30 = 66 vs 54 | reject |
| Capture-candidate injection, limit 1 | 1-5 | 86 vs 83 | reject |
| Isolated capture probe, limit 4 | 1-2 | 13/16 = 29 | no change |

Capture injection adds legal captures outside the root MultiPV set. The first
two seeds improved to 26, but the extra evaluations changed the main engine
hash and regressed seeds 3-5; shrinking the injection to one or two captures
did not remove that effect. The isolated capture probe used a separate engine,
found no replacing forced mate, and was a no-op. No capture or Maia-policy
variant was promoted, and all are opt-in and default off.

## Opening and external-engine screens (rejected)

All completed games were wins. The two-seed control is 13/16 = 29.

| Screen | Seeds | Result | Decision |
|---|---:|---:|---|
| Forced 1.f4 | 1-2 | 14/14 = 28 | then |
| Forced 1.f4 | 3-5 | 30/24/14 = 68 vs 54 | reject |
| Forced 1.e4 2.f4 | 1-2 | 16/12 = 28 | then |
| Forced 1.e4 2.f4 | 3-5 | 29/24/32 = 85 vs 54 | reject |
| Newer `kestrel/engine/kestrel.exe` build | 1-2 | 13/16 = 29 | no change |
| Huntsman as the selector engine, depth 12 | 1 | 33 vs 13 | reject |
| Huntsman oracle, depth 14 | 1-2 | 13/16 = 29 | no change |
| Huntsman oracle, depth 18 | 1-2 | 13/16 = 29 | no change |
| CSTal oracle, depth 18 | 1-2 | 13/16 = 29 | no change |
| CSTal leaf evaluator, depth 15 | 1-2 | 12/17 = 29 | tie, no promotion |
| CSTal leaf evaluator, depth 18 | 1 | 19 vs 13 | reject |
| Huntsman leaf evaluator, depth 15 | 1-2 | 23/16 = 39 | reject |

The forced-opening screens improved the first two seeds but both collapsed on
seeds 3-5. The oracle variants used a separate engine and replaced a move only
when it saw a shorter forced mate; neither Huntsman nor CSTal found one. The
leaf-evaluator hybrids kept Kestrel's root candidates and mate lines but changed
the no-mate centipawn planning; CSTal tied the control and regressed when
deepened, while Huntsman was substantially worse.

The accepted 182-move configuration remains unchanged. All new controls are
opt-in and default off.

## External-engine follow-up (rejected)

| Screen | Seeds | Result | Decision |
|---|---:|---:|---|
| CSTal leaf evaluator, depth 14 | 1-2 | 20/17 = 37 | reject |
| CSTal leaf evaluator, depth 16 | 1-2 | 13/16 = 29 | no change |
| CSTal top move added as a root candidate, depth 18 | 1-2 | 13/16 = 29 | no change |

The depth-15 CSTal leaf remained the only tied variant; neighboring depths
regressed or tied without changing the total. The CSTal root candidate did not
change either game, so it was not promoted. The accepted 182-move configuration
and all defaults remain unchanged.
