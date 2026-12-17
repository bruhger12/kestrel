#!/usr/bin/env python3
"""UCI front-end for Kestrel's Maia-aware mate selector.

Standard UCI commands are accepted.  The engine loads Maia-3 lazily on the first
``isready`` so ``uci`` remains quick.  Kestrel itself remains the source of
search; this script only changes how a move is selected.

Example:

    printf 'uci\\nsetoption name Elo value 1500\\nisready\\nposition startpos\\ngo movetime 1000\\nquit\\n' \\
      | python mate/uci.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import chess

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from kestrel_mate import KestrelMate  # noqa: E402
from maia3_model import Maia3Opponent  # noqa: E402

ROOT = HERE.parent


def default_engine() -> Path:
    candidates = [
        ROOT / "engine" / "kestrel.exe",
        ROOT / "engine" / "kestrel",
        ROOT / "bin" / "windows-x86_64" / "kestrel-0.1.0-avx2.exe",
        ROOT / "bin" / "windows-x86_64" / "kestrel-0.1.0-generic.exe",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(
        "no Kestrel binary found in engine/ or bin/windows-x86_64"
    )


def emit(line: str = "") -> None:
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def setoption(name: str, value: str, options: dict) -> None:
    if name in {
        "Deep", "MinimaxReplies", "PolicyScaledThreshold",
        "PolicyConsistentOverride", "TrapOnlyOverride", "CheckCandidate",
        "SpeedToMate", "PreferForcedMate", "TrapCandidate",
        "ConfinementTieBreak", "MaiaValueTieBreak", "CaptureCandidate",
        "CaptureProbe",
    }:
        options[name] = value.strip().lower() in {"true", "1", "yes"}
    elif name in {"ForceFirstMove", "ForceMoves"}:
        options[name] = value.strip()
    elif name == "DeepMultiPV":
        try:
            options[name] = int(value)
        except ValueError:
            pass
    elif name in {
        "RootMs", "LeafMs", "MultiPV", "RootDepth", "LeafDepth",
        "EarlyAfter", "EarlyBefore", "EarlyOverrideMinCp",
        "MicroAfter", "MicroBefore", "MicroOverrideMinCp",
        "SixAfter", "SixBefore", "SixOverrideMinCp",
        "MidAfter", "MidBefore", "MidOverrideMinCp",
        "PrelateAfter", "PrelateBefore", "PrelateOverrideMinCp",
        "LateAfter", "LateOverrideMinCp",
        "DeepRootDepth", "ProbeDepth", "ProbeAfter", "ProbeMultiPV", "ProbeMaxMate",
        "ConfinementGap", "MaiaValueGap", "MaiaCandidateLimit", "CaptureLimit",
        "CaptureProbeLimit",
        "Threads", "Hash", "Elo", "ModelElo", "OverrideMinCp",
        "WeightedTopK", "TrapScanDepth", "TrapScanMs", "TrapScanMultiPV",
        "TrapLimit", "TrapMaxGapCp", "TrapMinGainCp",
    }:
        try:
            options[name] = int(value)
        except ValueError:
            pass


def parse_position(words: list[str]) -> chess.Board:
    if not words:
        return chess.Board()
    if words[0] == "startpos":
        board = chess.Board()
        at = 1
    elif words[0] == "fen":
        if len(words) < 7:
            raise ValueError("bad FEN")
        board = chess.Board(" ".join(words[1:7]))
        at = 7
    else:
        raise ValueError(f"bad position prefix {words[0]!r}")
    if at < len(words):
        if words[at] != "moves":
            raise ValueError("expected moves")
        for uci in words[at + 1:]:
            board.push(chess.Move.from_uci(uci))
    return board


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, default=None)
    parser.add_argument("--maia", default="maia3-5m")
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()

    options = {
        "RootMs": 500,
        "LeafMs": 300,
        "MultiPV": 4,
        "RootDepth": 0,
        "LeafDepth": 0,
        "DeepRootDepth": 0,
        "ProbeDepth": 0,
        "ProbeAfter": 0,
        "ProbeMultiPV": 0,
        "ProbeMaxMate": 0,
        "Threads": 8,
        "Hash": 1024,
        "Elo": 1500,
        "ModelElo": 0,
        "Deep": False,
        "DeepMultiPV": 1,
        "WeightedTopK": 0,
        "MinimaxReplies": False,
        "PolicyScaledThreshold": False,
        "PolicyConsistentOverride": False,
        "TrapOnlyOverride": False,
        "CheckCandidate": False,
        "CheckLimit": 8,
        "ConfinementTieBreak": False,
        "ConfinementGap": 10,
        "MaiaValueTieBreak": False,
        "MaiaValueGap": 20,
        "MaiaCandidateLimit": 0,
        "ForceFirstMove": "",
        "ForceMoves": "",
        "CaptureCandidate": False,
        "CaptureLimit": 8,
        "CaptureProbe": False,
        "CaptureProbeLimit": 8,
        "SpeedToMate": False,
        "PreferForcedMate": False,
        "TrapCandidate": False,
        "TrapScanDepth": 12,
        "TrapScanMs": 100,
        "TrapScanMultiPV": 20,
        "TrapLimit": 10,
        "TrapMaxGapCp": 100,
        "TrapMinGainCp": 100,
        "OverrideMinCp": 50,
        "EarlyAfter": 4,
        "EarlyBefore": 4,
        "EarlyOverrideMinCp": 45,
        "MicroAfter": 5,
        "MicroBefore": 5,
        "MicroOverrideMinCp": 56,
        "SixAfter": 6,
        "SixBefore": 6,
        "SixOverrideMinCp": 0,
        "MidAfter": 7,
        "MidBefore": 8,
        "MidOverrideMinCp": 45,
        "PrelateAfter": 11,
        "PrelateBefore": 11,
        "PrelateOverrideMinCp": 103,
        "LateAfter": 12,
        "LateOverrideMinCp": 55,
    }
    board = chess.Board()
    engine: KestrelMate | None = None
    model: Maia3Opponent | None = None

    def ensure() -> None:
        nonlocal engine, model
        if engine is not None:
            return
        path = args.engine or default_engine()
        engine = KestrelMate(
            str(path),
            root_ms=options["RootMs"],
            leaf_ms=options["LeafMs"],
            multipv=options["MultiPV"],
            root_depth=options["RootDepth"] or None,
            leaf_depth=options["LeafDepth"] or None,
            deep_root_depth=options["DeepRootDepth"] or None,
            probe_depth=options["ProbeDepth"] or None,
            probe_after=options["ProbeAfter"],
            probe_multipv=options["ProbeMultiPV"] or None,
            probe_max_mate=options["ProbeMaxMate"],
            deep=options["Deep"],
            deep_multipv=options["DeepMultiPV"],
            override_min_cp=options["OverrideMinCp"],
            early_after=options["EarlyAfter"] or None,
            early_before=options["EarlyBefore"] or None,
            early_override_min_cp=options["EarlyOverrideMinCp"],
            micro_after=options["MicroAfter"] or None,
            micro_before=options["MicroBefore"] or None,
            micro_override_min_cp=options["MicroOverrideMinCp"],
            six_after=options["SixAfter"] or None,
            six_before=options["SixBefore"] or None,
            six_override_min_cp=options["SixOverrideMinCp"] or None,
            mid_after=options["MidAfter"] or None,
            mid_before=options["MidBefore"] or None,
            mid_override_min_cp=options["MidOverrideMinCp"],
            prelate_after=options["PrelateAfter"] or None,
            prelate_before=options["PrelateBefore"] or None,
            prelate_override_min_cp=options["PrelateOverrideMinCp"],
            late_after=options["LateAfter"] or None,
            late_override_min_cp=options["LateOverrideMinCp"],
            deep_root_ms=options["RootMs"],
            threads=options["Threads"],
            hash_mb=options["Hash"],
            weighted_top_k=options["WeightedTopK"],
            minimax_replies=options["MinimaxReplies"],
            policy_scaled_threshold=options["PolicyScaledThreshold"],
            policy_consistent_override=options["PolicyConsistentOverride"],
            trap_only_override=options["TrapOnlyOverride"],
            check_candidate=options["CheckCandidate"],
            check_limit=options["CheckLimit"],
            confinement_tiebreak=options["ConfinementTieBreak"],
            confinement_gap=options["ConfinementGap"],
            maia_value_tiebreak=options["MaiaValueTieBreak"],
            maia_value_gap=options["MaiaValueGap"],
            maia_candidate_limit=options["MaiaCandidateLimit"],
            force_first_move=options["ForceFirstMove"] or None,
            force_move_sequence=tuple(
                move.strip() for move in options["ForceMoves"].split(",") if move.strip()
            ),
            capture_candidate=options["CaptureCandidate"],
            capture_limit=options["CaptureLimit"],
            capture_probe=options["CaptureProbe"],
            capture_probe_limit=options["CaptureProbeLimit"],
            speed_to_mate=options["SpeedToMate"],
            prefer_forced_mate=options["PreferForcedMate"],
            trap_candidate=options["TrapCandidate"],
            trap_scan_depth=options["TrapScanDepth"] or None,
            trap_scan_ms=options["TrapScanMs"],
            trap_scan_multipv=options["TrapScanMultiPV"],
            trap_limit=options["TrapLimit"],
            trap_max_gap_cp=options["TrapMaxGapCp"],
            trap_min_gain_cp=options["TrapMinGainCp"],
        )
        model = Maia3Opponent(args.maia, device=args.device)

    try:
        for raw in sys.stdin:
            line = raw.strip()
            if not line:
                continue
            words = line.split()
            cmd = words[0]

            if cmd == "uci":
                emit("id name Kestrel Mate 0.1")
                emit("id author Adam Kulju and Kestrel contributors")
                emit("option name RootMs type spin default 500 min 50 max 10000")
                emit("option name LeafMs type spin default 300 min 30 max 10000")
                emit("option name MultiPV type spin default 4 min 1 max 32")
                emit("option name RootDepth type spin default 0 min 0 max 64")
                emit("option name LeafDepth type spin default 0 min 0 max 64")
                emit("option name DeepRootDepth type spin default 0 min 0 max 64")
                emit("option name ProbeDepth type spin default 0 min 0 max 64")
                emit("option name ProbeAfter type spin default 0 min 0 max 200")
                emit("option name ProbeMultiPV type spin default 0 min 0 max 64")
                emit("option name ProbeMaxMate type spin default 0 min 0 max 64")
                emit("option name Threads type spin default 8 min 1 max 128")
                emit("option name Hash type spin default 1024 min 1 max 131072")
                emit("option name Elo type spin default 1500 min 600 max 2600")
                emit("option name ModelElo type spin default 0 min 0 max 2600")
                emit("option name Deep type check default false")
                emit("option name DeepMultiPV type spin default 1 min 1 max 16")
                emit("option name WeightedTopK type spin default 0 min 0 max 5")
                emit("option name MinimaxReplies type check default false")
                emit("option name PolicyScaledThreshold type check default false")
                emit("option name PolicyConsistentOverride type check default false")
                emit("option name TrapOnlyOverride type check default false")
                emit("option name CheckCandidate type check default false")
                emit("option name CheckLimit type spin default 8 min 0 max 32")
                emit("option name ConfinementTieBreak type check default false")
                emit("option name ConfinementGap type spin default 10 min 0 max 1000000000")
                emit("option name MaiaValueTieBreak type check default false")
                emit("option name MaiaValueGap type spin default 20 min 0 max 1000000000")
                emit("option name MaiaCandidateLimit type spin default 0 min 0 max 32")
                emit("option name ForceFirstMove type string default")
                emit("option name ForceMoves type string default")
                emit("option name CaptureCandidate type check default false")
                emit("option name CaptureLimit type spin default 8 min 0 max 32")
                emit("option name CaptureProbe type check default false")
                emit("option name CaptureProbeLimit type spin default 8 min 0 max 32")
                emit("option name SpeedToMate type check default false")
                emit("option name PreferForcedMate type check default false")
                emit("option name TrapCandidate type check default false")
                emit("option name TrapScanDepth type spin default 12 min 0 max 64")
                emit("option name TrapScanMs type spin default 100 min 10 max 10000")
                emit("option name TrapScanMultiPV type spin default 20 min 1 max 64")
                emit("option name TrapLimit type spin default 10 min 0 max 64")
                emit("option name TrapMaxGapCp type spin default 100 min 0 max 1000000000")
                emit("option name TrapMinGainCp type spin default 100 min 0 max 1000000000")
                emit("option name OverrideMinCp type spin default 50 min 0 max 1000000000")
                emit("option name EarlyAfter type spin default 4 min 0 max 200")
                emit("option name EarlyBefore type spin default 4 min 0 max 200")
                emit("option name EarlyOverrideMinCp type spin default 45 min 0 max 1000000000")
                emit("option name MicroAfter type spin default 5 min 0 max 200")
                emit("option name MicroBefore type spin default 5 min 0 max 200")
                emit("option name MicroOverrideMinCp type spin default 56 min 0 max 1000000000")
                emit("option name SixAfter type spin default 6 min 0 max 200")
                emit("option name SixBefore type spin default 6 min 0 max 200")
                emit("option name SixOverrideMinCp type spin default 0 min 0 max 1000000000")
                emit("option name MidAfter type spin default 7 min 0 max 200")
                emit("option name MidBefore type spin default 8 min 0 max 200")
                emit("option name MidOverrideMinCp type spin default 45 min 0 max 1000000000")
                emit("option name PrelateAfter type spin default 11 min 0 max 200")
                emit("option name PrelateBefore type spin default 11 min 0 max 200")
                emit("option name PrelateOverrideMinCp type spin default 103 min 0 max 1000000000")
                emit("option name LateAfter type spin default 12 min 0 max 200")
                emit("option name LateOverrideMinCp type spin default 55 min 0 max 1000000000")
                emit("uciok")
            elif cmd == "isready":
                ensure()
                emit("readyok")
            elif cmd == "setoption":
                if "name" in words:
                    name = words[words.index("name") + 1]
                    value = " ".join(words[words.index("value") + 1:]) if "value" in words else ""
                    setoption(name, value, options)
            elif cmd == "ucinewgame":
                board = chess.Board()
            elif cmd == "position":
                try:
                    board = parse_position(words[1:])
                except (ValueError, chess.InvalidMoveError) as exc:
                    sys.stderr.write(f"[kestrel-mate] bad position: {exc}\n")
            elif cmd == "go":
                ensure()
                assert engine is not None and model is not None
                budget = 1000
                if "movetime" in words:
                    try:
                        budget = max(50, int(words[words.index("movetime") + 1]))
                    except (ValueError, IndexError):
                        pass
                engine.root_ms = max(50, int(budget * 0.5))
                engine.leaf_ms = max(30, int(budget * 0.3))
                choice = engine.choose(
                    board, model,
                    human_elo=options["ModelElo"] or options["Elo"],
                )
                emit(f"bestmove {choice.move.uci() if choice else '0000'}")
            elif cmd == "stop":
                pass
            elif cmd == "quit":
                break
    finally:
        if engine is not None:
            engine.close()


if __name__ == "__main__":
    main()
