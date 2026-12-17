"""Unit tests for the opt-in mate-selector experiment modes.

These tests use a fake opponent model and monkeypatch leaf evaluation; they do
not require Maia or the Kestrel binary.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import chess

MATE_DIR = Path(__file__).resolve().parents[1] / "mate"
sys.path.insert(0, str(MATE_DIR))

from kestrel_mate import Choice, KestrelMate, _speed_adjusted_cp  # noqa: E402


class FixedModel:
    def __init__(self, probs: dict[str, float]) -> None:
        self.probs = probs

    def predict(self, board: chess.Board, elo_self: int = 1500, elo_oppo: int = 1500):
        return self.probs, 0.5


def blank_selector(**overrides) -> KestrelMate:
    selector = object.__new__(KestrelMate)
    selector.weighted_top_k = 0
    selector.minimax_replies = False
    selector.policy_scaled_threshold = False
    selector.policy_consistent_override = False
    selector.trap_only_override = False
    selector.check_candidate = False
    selector.check_limit = 8
    selector.speed_to_mate = False
    selector.prefer_forced_mate = False
    selector.trap_candidate = False
    selector.trap_scan_depth = 12
    selector.trap_scan_ms = 100
    selector.trap_scan_multipv = 20
    selector.trap_limit = 10
    selector.trap_max_gap_cp = 100
    selector.trap_min_gain_cp = 100
    for key, value in overrides.items():
        setattr(selector, key, value)
    return selector


class SelectorModeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.board = chess.Board()
        self.board.push_uci("e2e4")

    def test_weighted_top_k_uses_both_replies(self) -> None:
        selector = blank_selector(weighted_top_k=2)
        model = FixedModel({"d7d5": 0.75, "g8f6": 0.25})

        def leaf(board: chess.Board):
            if board.move_stack[-1].uci() == "d7d5":
                return (1, 0, -300), None, 300
            return (1, 0, -100), None, 100

        selector._leaf_rank = leaf  # type: ignore[method-assign]
        result = selector._weighted_leaf_rank(self.board, model, 1500)
        self.assertIsNotNone(result)
        assert result is not None
        rank, mate, cp, reply, policy = result
        self.assertEqual(cp, 250)
        self.assertEqual(rank, (1, 0, -250))
        self.assertIsNone(mate)
        self.assertEqual(reply, chess.Move.from_uci("d7d5"))
        self.assertAlmostEqual(policy, 0.75)

    def test_minimax_uses_worst_reply_when_top_is_uncertain(self) -> None:
        selector = blank_selector(minimax_replies=True)
        model = FixedModel({"d7d5": 0.40, "g8f6": 0.35})

        def leaf(board: chess.Board):
            if board.move_stack[-1].uci() == "d7d5":
                return (1, 0, -300), None, 300
            return (1, 0, -100), None, 100

        selector._leaf_rank = leaf  # type: ignore[method-assign]
        result = selector._minimax_leaf_rank(self.board, model, 1500)
        self.assertIsNotNone(result)
        assert result is not None
        rank, mate, cp, reply, policy = result
        self.assertEqual(cp, 100)
        self.assertEqual(rank, (1, 0, -100))
        self.assertEqual(reply, chess.Move.from_uci("d7d5"))
        self.assertAlmostEqual(policy, 0.40)

    def test_minimax_uses_only_top_reply_when_confident(self) -> None:
        selector = blank_selector(minimax_replies=True)
        model = FixedModel({"d7d5": 0.70, "g8f6": 0.20})

        def leaf(board: chess.Board):
            if board.move_stack[-1].uci() == "d7d5":
                return (1, 0, -300), None, 300
            return (1, 0, -100), None, 100

        selector._leaf_rank = leaf  # type: ignore[method-assign]
        result = selector._minimax_leaf_rank(self.board, model, 1500)
        self.assertIsNotNone(result)
        assert result is not None
        _rank, _mate, cp, _reply, _policy = result
        self.assertEqual(cp, 300)

    def test_speed_adjustment_is_non_negative_bonus(self) -> None:
        board = chess.Board("4k3/8/8/8/8/8/5PPP/4K3 w - - 0 1")
        self.assertGreaterEqual(_speed_adjusted_cp(board, 100), 100)

    def test_choice_points_counts_black_decision_nodes(self) -> None:
        selector = blank_selector()
        pv = [
            chess.Move.from_uci("e2e4"),
            chess.Move.from_uci("e7e5"),
            chess.Move.from_uci("g1f3"),
            chess.Move.from_uci("b8c6"),
        ]
        self.assertEqual(selector._choice_points(chess.Board(), pv), 2)
        self.assertIsNone(selector._choice_points(chess.Board(), []))

    def test_forcedness_rank_prefers_fewer_choice_points(self) -> None:
        selector = blank_selector(prefer_forced_mate=True)
        forced = selector._forcedness_rank(3, 100, 0)
        flexible = selector._forcedness_rank(3, 900, 2)
        self.assertLess(forced, flexible)
        self.assertLess(forced, selector._forcedness_rank(2, 900, 1))

    def test_trap_candidate_is_appended_when_leaf_lead_is_clear(self) -> None:
        selector = blank_selector(trap_candidate=True, trap_limit=2)
        selector._candidates = lambda board, **kwargs: [  # type: ignore[method-assign]
            (chess.Move.from_uci("g1f3"), None, 20),
            (chess.Move.from_uci("b1c3"), None, 20),
        ]
        selector._one_ply_rank = lambda board, model, elo: (  # type: ignore[method-assign]
            (1, 0, -200),
            None,
            200,
            chess.Move.from_uci("e7e5"),
            0.5,
            None,
        )
        root_best = chess.Move.from_uci("e2e4")
        ranked = [
            Choice(
                root_best, None, 50, None, root_best, (1, 0, -50), 0.5,
                branch="one_ply",
            )
        ]
        selector._inject_trap_candidate(
            chess.Board(), ranked, root_best, FixedModel({}), 1500
        )
        self.assertEqual(len(ranked), 2)
        self.assertEqual(ranked[-1].branch, "trap")
        self.assertEqual(ranked[-1].cp, 200)


if __name__ == "__main__":
    unittest.main()
