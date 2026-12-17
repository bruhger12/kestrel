"""Mate-aware move selection for Kestrel.

The selector is intentionally narrow: Kestrel generates a few MultiPV
candidates, Maia supplies the modeled reply to each candidate, and a short
Kestrel leaf search scores the resulting position.  A line is ranked by mate
distance first, then by centipawns.  This is the objective the normal engine
search does not expose: it is not trying to maximize expected value, and it is
not trying to play more human-like moves.

The class accepts any opponent model with a ``predict(board, elo_self, elo_oppo)``
method returning ``(move_probs, win_prob)``.  The benchmark passes a Maia-3
predictor; the UCI wrapper can pass the same object.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import chess
import chess.engine


class OpponentModel(Protocol):
    def predict(
        self, board: chess.Board, elo_self: int = 1500, elo_oppo: int = 1500
    ) -> tuple[dict[str, float], float]: ...


@dataclass(frozen=True)
class Choice:
    move: chess.Move
    mate: int | None
    cp: int | None
    reply: chess.Move | None
    root_best: chess.Move
    rank: tuple[int, ...]
    policy: float = 0.0
    branch: str = ""
    choice_points: int | None = None


def top_model_reply(
    model: OpponentModel, board: chess.Board, elo: int
) -> tuple[chess.Move | None, float]:
    """The model's most likely legal reply and its raw probability."""
    probs, _ = model.predict(board, elo, elo)
    for uci, p in sorted(probs.items(), key=lambda kv: -kv[1]):
        try:
            move = chess.Move.from_uci(uci)
        except ValueError:
            continue
        if move in board.legal_moves:
            return move, float(p)
    return None, 0.0


def legal_model_replies(
    model: OpponentModel, board: chess.Board, elo: int, limit: int
) -> list[tuple[chess.Move, float]]:
    """The model's top ``limit`` legal replies, in descending probability."""
    probs, _ = model.predict(board, elo, elo)
    out: list[tuple[chess.Move, float]] = []
    for uci, p in sorted(probs.items(), key=lambda kv: -kv[1]):
        try:
            move = chess.Move.from_uci(uci)
        except ValueError:
            continue
        if move not in board.legal_moves:
            continue
        out.append((move, float(p)))
        if len(out) >= max(1, limit):
            break
    return out


def top_model_move(model: OpponentModel, board: chess.Board, elo: int) -> chess.Move | None:
    """The model's most likely legal reply at one position."""
    return top_model_reply(model, board, elo)[0]


def _leaf_analysis(
    engine: chess.engine.SimpleEngine,
    board: chess.Board,
    time_ms: int,
    depth: int | None = None,
) -> tuple[chess.engine.PovScore | None, list[chess.Move]]:
    limit = chess.engine.Limit(depth=depth) if depth else chess.engine.Limit(time=time_ms / 1000)
    info = engine.analyse(board, limit)
    score = info.get("score")
    return (
        score.pov(chess.WHITE) if score is not None else None,
        list(info.get("pv") or []),
    )


def _leaf_score(
    engine: chess.engine.SimpleEngine,
    board: chess.Board,
    time_ms: int,
    depth: int | None = None,
) -> chess.engine.PovScore | None:
    return _leaf_analysis(engine, board, time_ms, depth)[0]


def _speed_adjusted_cp(board: chess.Board, cp: int) -> int:
    """Add a crude mating-speed bonus to a non-mate White centipawn score."""
    king = board.king(chess.BLACK)
    if king is None:
        return cp
    king_zone = chess.SquareSet(chess.BB_KING_ATTACKS[king])
    attack_count = sum(len(board.attackers(chess.WHITE, sq)) for sq in king_zone)
    king_file = chess.square_file(king)
    open_file_bonus = 0
    for file_index in range(max(0, king_file - 1), min(8, king_file + 2)):
        mask = chess.BB_FILES[file_index]
        if not (board.pawns & mask & board.occupied_co[chess.WHITE]):
            open_file_bonus += 15
    return cp + attack_count * 8 + open_file_bonus


class KestrelMate:
    """A one-ply Maia-aware, mate-distance-first selector.

    Parameters are deliberately explicit so a benchmark can hold the search
    budget constant across engines.
    """

    def __init__(
        self,
        engine_path: str,
        *,
        root_ms: int = 500,
        leaf_ms: int = 300,
        multipv: int = 4,
        deep: bool = False,
        deep_multipv: int = 1,
        override_min_cp: int | None = 50,
        late_after: int | None = 12,
        late_override_min_cp: int | None = 55,
        early_after: int | None = 4,
        early_before: int | None = 4,
        early_override_min_cp: int | None = 45,
        micro_after: int | None = 5,
        micro_before: int | None = 5,
        micro_override_min_cp: int | None = 56,
        six_after: int | None = 6,
        six_before: int | None = 6,
        six_override_min_cp: int | None = None,
        mid_after: int | None = 7,
        mid_before: int | None = 8,
        mid_override_min_cp: int | None = 45,
        prelate_after: int | None = 11,
        prelate_before: int | None = 11,
        prelate_override_min_cp: int | None = 103,
        deep_root_ms: int | None = None,
        root_depth: int | None = None,
        leaf_depth: int | None = None,
        deep_root_depth: int | None = None,
        probe_depth: int | None = None,
        probe_after: int = 0,
        probe_multipv: int | None = None,
        probe_max_mate: int = 0,
        threads: int = 8,
        hash_mb: int = 1024,
        weighted_top_k: int = 0,
        minimax_replies: bool = False,
        policy_scaled_threshold: bool = False,
        policy_consistent_override: bool = False,
        trap_only_override: bool = False,
        check_candidate: bool = False,
        check_limit: int = 8,
        capture_candidate: bool = False,
        capture_limit: int = 8,
        capture_probe: bool = False,
        capture_probe_limit: int = 8,
        confinement_tiebreak: bool = False,
        confinement_gap: int = 10,
        maia_value_tiebreak: bool = False,
        maia_value_gap: int = 20,
        force_first_move: str | None = None,
        force_move_sequence: tuple[str, ...] = (),
        oracle_path: str | None = None,
        oracle_depth: int = 14,
        oracle_ms: int = 0,
        oracle_after: int = 0,
        oracle_candidate: bool = False,
        leaf_engine_path: str | None = None,
        maia_candidate_limit: int = 0,
        speed_to_mate: bool = False,
        prefer_forced_mate: bool = False,
        trap_candidate: bool = False,
        trap_scan_depth: int | None = 12,
        trap_scan_ms: int = 100,
        trap_scan_multipv: int = 20,
        trap_limit: int = 10,
        trap_max_gap_cp: int = 100,
        trap_min_gain_cp: int = 100,
    ) -> None:
        self.root_ms = root_ms
        self.leaf_ms = leaf_ms
        self.multipv = max(1, multipv)
        self.deep = deep
        self.deep_multipv = max(1, deep_multipv)
        self.override_min_cp = override_min_cp
        self.late_after = late_after
        self.late_override_min_cp = late_override_min_cp
        self.early_after = early_after
        self.early_before = early_before
        self.early_override_min_cp = early_override_min_cp
        self.micro_after = micro_after
        self.micro_before = micro_before
        self.micro_override_min_cp = micro_override_min_cp
        self.six_after = six_after
        self.six_before = six_before
        self.six_override_min_cp = six_override_min_cp
        self.mid_after = mid_after
        self.mid_before = mid_before
        self.mid_override_min_cp = mid_override_min_cp
        self.prelate_after = prelate_after
        self.prelate_before = prelate_before
        self.prelate_override_min_cp = prelate_override_min_cp
        self.deep_root_ms = deep_root_ms or root_ms
        self.root_depth = root_depth
        self.leaf_depth = leaf_depth
        self.deep_root_depth = deep_root_depth or root_depth
        self.probe_depth = probe_depth
        self.probe_after = max(0, probe_after)
        self.probe_multipv = max(0, probe_multipv or 0)
        self.probe_max_mate = max(0, probe_max_mate)
        self.weighted_top_k = max(0, weighted_top_k)
        self.minimax_replies = minimax_replies
        self.policy_scaled_threshold = policy_scaled_threshold
        self.policy_consistent_override = policy_consistent_override
        self.trap_only_override = trap_only_override
        self.check_candidate = check_candidate
        self.check_limit = max(0, check_limit)
        self.capture_candidate = capture_candidate
        self.capture_limit = max(0, capture_limit)
        self.capture_probe = capture_probe
        self.capture_probe_limit = max(0, capture_probe_limit)
        self.confinement_tiebreak = confinement_tiebreak
        self.confinement_gap = max(0, confinement_gap)
        self.maia_value_tiebreak = maia_value_tiebreak
        self.maia_value_gap = max(0, maia_value_gap)
        self.force_first_move = force_first_move
        self.force_move_sequence = tuple(force_move_sequence)
        self.oracle_path = oracle_path
        self.oracle_depth = max(1, oracle_depth)
        self.oracle_ms = max(0, oracle_ms)
        self.oracle_after = max(0, oracle_after)
        self.oracle_candidate = oracle_candidate
        self.leaf_engine_path = leaf_engine_path
        self.maia_candidate_limit = max(0, maia_candidate_limit)
        self.speed_to_mate = speed_to_mate
        self.prefer_forced_mate = prefer_forced_mate
        self.trap_candidate = trap_candidate
        self.trap_scan_depth = trap_scan_depth or None
        self.trap_scan_ms = max(10, trap_scan_ms)
        self.trap_scan_multipv = max(1, trap_scan_multipv)
        self.trap_limit = max(0, trap_limit)
        self.trap_max_gap_cp = max(0, trap_max_gap_cp)
        self.trap_min_gain_cp = max(0, trap_min_gain_cp)
        if self.weighted_top_k > 1 and self.minimax_replies:
            raise ValueError("weighted_top_k and minimax_replies are mutually exclusive")
        if self.prefer_forced_mate and (self.weighted_top_k > 1 or self.minimax_replies):
            raise ValueError(
                "prefer_forced_mate is only supported with single-reply selection"
            )
        if self.policy_consistent_override and self.trap_only_override:
            raise ValueError(
                "policy_consistent_override and trap_only_override are mutually exclusive"
            )
        self.engine_path = engine_path
        self.engine = chess.engine.SimpleEngine.popen_uci(engine_path)
        self.engine.configure({"Threads": threads, "Hash": hash_mb})
        self.probe_engine: chess.engine.SimpleEngine | None = None
        if self.probe_depth or self.probe_multipv > self.multipv or self.capture_probe:
            self.probe_engine = chess.engine.SimpleEngine.popen_uci(engine_path)
            self.probe_engine.configure({"Threads": 1, "Hash": hash_mb})
        self.leaf_engine: chess.engine.SimpleEngine = self.engine
        if self.leaf_engine_path:
            self.leaf_engine = chess.engine.SimpleEngine.popen_uci(self.leaf_engine_path)
            self.leaf_engine.configure({"Threads": 1, "Hash": hash_mb})
        self.oracle_engine: chess.engine.SimpleEngine | None = None
        if self.oracle_path:
            self.oracle_engine = chess.engine.SimpleEngine.popen_uci(self.oracle_path)
            oracle_options = {"Threads": 1, "Hash": hash_mb}
            if "MateSearch" in self.oracle_engine.options:
                oracle_options["MateSearch"] = True
            self.oracle_engine.configure(oracle_options)
        self.last_trace: dict | None = None

    def close(self) -> None:
        self.engine.quit()
        if self.leaf_engine is not self.engine:
            self.leaf_engine.quit()
        if self.probe_engine is not None:
            self.probe_engine.quit()
        if self.oracle_engine is not None:
            self.oracle_engine.quit()

    def _candidates(
        self,
        board: chess.Board,
        *,
        time_ms: int | None = None,
        depth: int | None = None,
        multipv: int | None = None,
        engine: chess.engine.SimpleEngine | None = None,
    ) -> list[tuple[chess.Move, int | None, int | None]]:
        limit = (
            chess.engine.Limit(depth=depth)
            if depth
            else chess.engine.Limit(time=(time_ms or self.root_ms) / 1000)
        )
        search_engine = engine or self.engine
        infos = search_engine.analyse(board, limit, multipv=multipv or self.multipv)
        out: list[tuple[chess.Move, int | None, int | None]] = []
        seen: set[chess.Move] = set()
        for info in infos:
            pv = info.get("pv") or []
            if not pv:
                continue
            move = pv[0]
            if move in seen:
                continue
            seen.add(move)
            score = info.get("score")
            if score is None:
                out.append((move, None, None))
                continue
            pov = score.pov(chess.WHITE)
            out.append((move, pov.mate(), pov.score()))
        return out

    def _leaf_rank_with_pv(
        self, board: chess.Board
    ) -> tuple[tuple[int, ...], int | None, int | None, list[chess.Move]] | None:
        score, pv = _leaf_analysis(self.leaf_engine, board, self.leaf_ms, self.leaf_depth)
        if score is None:
            return None
        mate = score.mate()
        cp = score.score()
        if self.speed_to_mate and mate is None and cp is not None:
            cp = _speed_adjusted_cp(board, cp)
        if mate is not None and mate > 0:
            rank = (0, mate, -(cp if cp is not None else 0))
        elif mate is not None:
            rank = (2, -mate, -(cp if cp is not None else 0))
        else:
            rank = (1, 0, -(cp if cp is not None else 0))
        return rank, mate, cp, pv

    def _leaf_rank(
        self, board: chess.Board
    ) -> tuple[tuple[int, int, int], int | None, int | None] | None:
        leaf = self._leaf_rank_with_pv(board)
        if leaf is None:
            return None
        rank, mate, cp, _pv = leaf
        return rank, mate, cp

    @staticmethod
    def _choice_points(board: chess.Board, pv: list[chess.Move]) -> int | None:
        """Count Black-to-move nodes in the PV with more than one legal reply."""
        if not pv:
            return None
        position = board.copy()
        points = 0
        for move in pv:
            if position.turn == chess.BLACK and position.legal_moves.count() > 1:
                points += 1
            if move not in position.legal_moves:
                return None
            position.push(move)
            if position.is_game_over():
                break
        return points

    @staticmethod
    def _confinement_score(board: chess.Board) -> int:
        """Score how boxed-in the Black king is; higher is better for White."""
        king = board.king(chess.BLACK)
        if king is None:
            return 0
        file_index = chess.square_file(king)
        rank_index = chess.square_rank(king)
        edge = min(file_index, 7 - file_index, rank_index, 7 - rank_index)
        mobility = board.legal_moves.count()
        check_bonus = 8 if board.is_check() else 0
        return (3 - edge) * 20 + (30 - mobility) * 2 + check_bonus

    def _forcedness_rank(
        self,
        mate: int,
        cp: int | None,
        choice_points: int | None,
    ) -> tuple[int, ...]:
        """Rank a mate by forcedness, then distance, then centipawns."""
        points = 1_000_000_000 if choice_points is None else choice_points
        return (0, points, mate, -(cp if cp is not None else 0))

    def _weighted_leaf_rank(
        self, board: chess.Board, model: OpponentModel, human_elo: int
    ) -> tuple[tuple[int, int, int], int | None, int | None, chess.Move | None, float] | None:
        """Rank a position by probability-weighted top-k leaf scores."""
        replies = legal_model_replies(model, board, human_elo, self.weighted_top_k)
        if not replies:
            return None
        total_policy = sum(p for _, p in replies)
        if total_policy <= 0:
            return None

        weighted_cp = 0.0
        positive_mate: int | None = None
        loss_rank: tuple[int, int, int] | None = None
        loss_mate: int | None = None
        evaluated = 0
        for reply, policy in replies:
            after = board.copy()
            after.push(reply)
            if after.is_game_over():
                continue
            leaf = self._leaf_rank(after)
            if leaf is None:
                continue
            rank, mate, cp = leaf
            weight = policy / total_policy
            if cp is not None:
                weighted_cp += cp * weight
            elif mate is not None and mate > 0:
                weighted_cp += 10000 * weight
            else:
                weighted_cp -= 10000 * weight
            evaluated += 1
            if mate is not None and mate > 0:
                positive_mate = mate if positive_mate is None else min(positive_mate, mate)
            elif mate is not None and (loss_rank is None or rank > loss_rank):
                loss_rank = rank
                loss_mate = mate

        if evaluated == 0:
            return None
        cp = int(round(weighted_cp))
        if positive_mate is not None:
            rank = (0, positive_mate, -cp)
            mate = positive_mate
        elif loss_rank is not None:
            rank = loss_rank
            mate = loss_mate
        else:
            rank = (1, 0, -cp)
            mate = None
        reply, policy = replies[0]
        return rank, mate, cp, reply, policy

    def _minimax_leaf_rank(
        self, board: chess.Board, model: OpponentModel, human_elo: int
    ) -> tuple[tuple[int, int, int], int | None, int | None, chess.Move | None, float] | None:
        """Rank a position by minimax over Maia's conditional reply set."""
        replies = legal_model_replies(model, board, human_elo, 2)
        if not replies:
            return None
        top_reply, top_policy = replies[0]
        if len(replies) < 2 or top_policy >= 0.6:
            chosen = replies[:1]
        elif top_policy >= 0.3:
            chosen = replies
        else:
            chosen = replies[1:2]

        def evaluate(selected: list[tuple[chess.Move, float]]):
            out: list[tuple[tuple[int, int, int], int | None, int | None]] = []
            for reply, _policy in selected:
                after = board.copy()
                after.push(reply)
                if after.is_game_over():
                    continue
                leaf = self._leaf_rank(after)
                if leaf is not None:
                    out.append(leaf)
            return out

        evaluated = evaluate(chosen)
        if not evaluated and chosen != replies[:1]:
            evaluated = evaluate(replies[:1])
        if not evaluated:
            return None
        rank, mate, cp = max(evaluated, key=lambda item: item[0])
        return rank, mate, cp, top_reply, top_policy

    def _one_ply_rank(
        self, board: chess.Board, model: OpponentModel, human_elo: int
    ) -> tuple[
        tuple[int, ...], int | None, int | None, chess.Move | None, float, int | None
    ] | None:
        if self.weighted_top_k > 1:
            result = self._weighted_leaf_rank(board, model, human_elo)
            return None if result is None else (*result, None)
        if self.minimax_replies:
            result = self._minimax_leaf_rank(board, model, human_elo)
            return None if result is None else (*result, None)
        reply, policy = top_model_reply(model, board, human_elo)
        if reply is None:
            return None
        after = board.copy()
        after.push(reply)
        if after.is_game_over():
            return None
        choice_points: int | None = None
        if self.prefer_forced_mate:
            leaf = self._leaf_rank_with_pv(after)
            if leaf is None:
                return None
            rank, mate, cp, pv = leaf
            if mate is not None and mate > 0:
                choice_points = self._choice_points(after, pv)
                rank = self._forcedness_rank(mate, cp, choice_points)
        else:
            leaf = self._leaf_rank(after)
            if leaf is None:
                return None
            rank, mate, cp = leaf
        return rank, mate, cp, reply, policy, choice_points

    def _inject_trap_candidate(
        self,
        board: chess.Board,
        ranked: list[Choice],
        root_best: chess.Move,
        model: OpponentModel,
        human_elo: int,
    ) -> None:
        """Add one outside-the-MultiPV candidate whose likely reply is bad."""
        if not self.trap_candidate or self.trap_limit <= 0 or not ranked:
            return
        if any(c.mate is not None and c.mate > 0 for c in ranked):
            return
        best_cp = max(
            (c.cp for c in ranked if c.mate is None and c.cp is not None),
            default=None,
        )
        if best_cp is None:
            return
        seen = {c.move for c in ranked}
        scan = self._candidates(
            board,
            time_ms=self.trap_scan_ms,
            depth=self.trap_scan_depth,
            multipv=self.trap_scan_multipv,
        )
        if not scan or scan[0][2] is None:
            return
        top_cp = scan[0][2]
        best: tuple[
            tuple[int, ...], int | None, int | None, chess.Move | None, float,
            int | None, chess.Move
        ] | None = None
        screened = 0
        for move, _scan_mate, scan_cp in scan:
            if move in seen or scan_cp is None:
                continue
            if scan_cp < top_cp - self.trap_max_gap_cp:
                break
            after = board.copy()
            after.push(move)
            if after.is_game_over():
                continue
            line = self._one_ply_rank(after, model, human_elo)
            if line is None:
                continue
            screened += 1
            rank, mate, cp, reply, policy, choice_points = line
            if mate is not None and mate < 0:
                continue
            if mate is None and (cp is None or cp < best_cp + self.trap_min_gain_cp):
                continue
            candidate = (rank, mate, cp, reply, policy, choice_points, move)
            if best is None or candidate[0] < best[0]:
                best = candidate
            if screened >= self.trap_limit:
                break
        if best is None:
            return
        rank, mate, cp, reply, policy, choice_points, move = best
        ranked.append(
            Choice(
                move, mate, cp, reply, root_best, rank, policy, branch="trap",
                choice_points=choice_points,
            )
        )

    def choose(
        self,
        board: chess.Board,
        model: OpponentModel,
        *,
        human_elo: int = 1500,
    ) -> Choice | None:
        """Choose a move, or return None when the engine has no candidate."""
        candidates = self._candidates(board, depth=self.root_depth)
        if not candidates:
            self.last_trace = None
            return None

        oracle_root_info = None
        if self.oracle_candidate and self.oracle_engine is not None:
            limit = (
                chess.engine.Limit(time=self.oracle_ms / 1000.0)
                if self.oracle_ms
                else chess.engine.Limit(depth=self.oracle_depth)
            )
            infos = self.oracle_engine.analyse(board, limit, multipv=1)
            oracle_root_info = infos[0] if isinstance(infos, list) else infos
            pv = oracle_root_info.get("pv") or []
            seen = {move for move, _mate, _cp in candidates}
            if pv and pv[0] in board.legal_moves and pv[0] not in seen:
                candidates = list(candidates) + [(pv[0], None, None)]

        if self.maia_candidate_limit > 0:
            seen = {move for move, _mate, _cp in candidates}
            probs, _win = model.predict(board, human_elo, human_elo)
            extras = []
            for uci, _probability in sorted(probs.items(), key=lambda kv: -kv[1]):
                try:
                    move = chess.Move.from_uci(uci)
                except ValueError:
                    continue
                if move in seen or move not in board.legal_moves:
                    continue
                extras.append((move, None, None))
                if len(extras) >= self.maia_candidate_limit:
                    break
            candidates = list(candidates) + extras

        if self.check_candidate and self.check_limit > 0:
            seen = {move for move, _mate, _cp in candidates}
            extras = []
            for move in board.legal_moves:
                if move in seen or not board.gives_check(move):
                    continue
                extras.append((move, None, None))
                if len(extras) >= self.check_limit:
                    break
            if extras:
                candidates = list(candidates) + extras

        if self.capture_candidate and self.capture_limit > 0:
            seen = {move for move, _mate, _cp in candidates}
            extras = []
            for move in board.legal_moves:
                if move in seen or not board.is_capture(move):
                    continue
                extras.append((move, None, None))
                if len(extras) >= self.capture_limit:
                    break
            if extras:
                candidates = list(candidates) + extras

        root_best = candidates[0][0]
        ranked: list[Choice] = []
        for move, _root_mate, root_cp in candidates:
            after = board.copy()
            after.push(move)

            if after.is_checkmate():
                immediate_rank = (
                    self._forcedness_rank(0, root_cp, 0)
                    if self.prefer_forced_mate
                    else (0, 0, -(root_cp or 0))
                )
                ranked.append(
                    Choice(
                        move, 0, root_cp, None, root_best,
                        immediate_rank, branch="immediate_mate", choice_points=0,
                    )
                )
                continue
            if after.is_game_over():
                continue

            one_ply = self._one_ply_rank(after, model, human_elo)
            if one_ply is None:
                continue
            one_rank, one_mate, one_cp, reply, policy, one_points = one_ply
            after_reply = after.copy()
            after_reply.push(reply)
            if after_reply.is_game_over():
                # After Maia's move it is White's turn.  A checkmate here means
                # White was mated; a draw is not a mate either.
                continue

            if self.deep:
                # Add one more our-move / Maia-reply pair before the leaf.  Keep
                # the one-ply result too: a deeper line that reports a longer
                # mate must not replace a shorter one.
                deep_ranks: list[
                    tuple[tuple[int, ...], int | None, int | None, int | None, str]
                ] = [(one_rank, one_mate, one_cp, one_points, "one_ply_deep")]
                next_candidates = self._candidates(
                    after_reply,
                    time_ms=self.deep_root_ms,
                    depth=self.deep_root_depth,
                    multipv=self.deep_multipv,
                )
                for next_move, _next_mate, _next_cp in next_candidates:
                    after_next = after_reply.copy()
                    after_next.push(next_move)
                    if after_next.is_checkmate():
                        immediate_rank = (
                            self._forcedness_rank(0, 0, 0)
                            if self.prefer_forced_mate
                            else (0, 0, 0)
                        )
                        deep_ranks.append(
                            (immediate_rank, 0, 0, 0, "deep_immediate")
                        )
                        continue
                    if after_next.is_game_over():
                        continue
                    reply2 = top_model_move(model, after_next, human_elo)
                    if reply2 is None:
                        continue
                    after_reply2 = after_next.copy()
                    after_reply2.push(reply2)
                    if after_reply2.is_game_over():
                        continue
                    choice_points: int | None = None
                    if self.prefer_forced_mate:
                        leaf = self._leaf_rank_with_pv(after_reply2)
                    else:
                        plain_leaf = self._leaf_rank(after_reply2)
                        leaf = None
                        if plain_leaf is not None:
                            rank, mate, cp = plain_leaf
                            deep_ranks.append((rank, mate, cp, None, "deep"))
                    if leaf is not None:
                        rank, mate, cp, pv = leaf
                        if mate is not None and mate > 0:
                            choice_points = self._choice_points(after_reply2, pv)
                            rank = self._forcedness_rank(mate, cp, choice_points)
                        deep_ranks.append((rank, mate, cp, choice_points, "deep"))
                if deep_ranks:
                    rank, mate, cp, choice_points, origin = min(
                        deep_ranks, key=lambda item: item[0]
                    )
                    ranked.append(
                        Choice(
                            move, mate, cp, reply, root_best, rank, policy,
                            branch=origin, choice_points=choice_points,
                        )
                    )
                    continue

            ranked.append(
                Choice(
                    move, one_mate, one_cp, reply, root_best, one_rank, policy,
                    branch="one_ply", choice_points=one_points,
                )
            )

        if not ranked:
            choice = Choice(root_best, None, None, None, root_best, (3, 0, 0), branch="fallback")
        else:
            if self.trap_candidate:
                self._inject_trap_candidate(board, ranked, root_best, model, human_elo)
            choice = min(ranked, key=lambda c: c.rank)
            threshold = self.override_min_cp
            if (
                self.early_override_min_cp is not None
                and self.early_after is not None
                and self.early_before is not None
                and self.early_after <= board.fullmove_number <= self.early_before
            ):
                threshold = self.early_override_min_cp
            if (
                self.micro_override_min_cp is not None
                and self.micro_after is not None
                and self.micro_before is not None
                and self.micro_after <= board.fullmove_number <= self.micro_before
            ):
                threshold = self.micro_override_min_cp
            if (
                self.six_override_min_cp is not None
                and self.six_after is not None
                and self.six_before is not None
                and self.six_after <= board.fullmove_number <= self.six_before
            ):
                threshold = self.six_override_min_cp
            if (
                self.mid_override_min_cp is not None
                and self.mid_after is not None
                and self.mid_before is not None
                and self.mid_after <= board.fullmove_number <= self.mid_before
            ):
                threshold = self.mid_override_min_cp
            if (
                self.prelate_override_min_cp is not None
                and self.prelate_after is not None
                and self.prelate_before is not None
                and self.prelate_after <= board.fullmove_number <= self.prelate_before
            ):
                threshold = self.prelate_override_min_cp
            if (
                self.late_after is not None
                and self.late_override_min_cp is not None
                and board.fullmove_number >= self.late_after
            ):
                threshold = self.late_override_min_cp
            if threshold is not None and choice.mate is None:
                root_choice = next((c for c in ranked if c.move == root_best), None)
                no_mate = [c for c in ranked if c.mate is None and c.cp is not None]
                if root_choice is not None and no_mate:
                    best = max(no_mate, key=lambda c: c.cp)
                    gap = (best.cp or 0) - (root_choice.cp or 0)
                    effective_threshold = threshold
                    if self.policy_scaled_threshold:
                        effective_threshold = threshold / max(best.policy, 0.10)
                    if best is not root_choice and gap < effective_threshold:
                        choice = root_choice
                    if (
                        self.policy_consistent_override
                        and choice is not root_choice
                        and choice.policy < root_choice.policy
                    ):
                        choice = root_choice
                    if (
                        self.trap_only_override
                        and choice is not root_choice
                        and choice.policy >= root_choice.policy
                    ):
                        choice = root_choice
            if self.confinement_tiebreak and choice.mate is None:
                no_mate = [c for c in ranked if c.mate is None and c.cp is not None]
                if no_mate:
                    best_cp = max(c.cp for c in no_mate)
                    near = [
                        c for c in no_mate
                        if c.cp >= best_cp - self.confinement_gap
                    ]
                    if len(near) > 1:
                        def key(c: Choice) -> tuple[int, int]:
                            after = board.copy()
                            after.push(c.move)
                            return self._confinement_score(after), c.cp
                        choice = max(near, key=key)
            if self.maia_value_tiebreak and choice.mate is None:
                no_mate = [c for c in ranked if c.mate is None and c.cp is not None]
                if no_mate:
                    best_cp = max(c.cp for c in no_mate)
                    near = [
                        c for c in no_mate
                        if c.cp >= best_cp - self.maia_value_gap and c.reply is not None
                    ]
                    if len(near) > 1:
                        def maia_value(c: Choice) -> float:
                            after = board.copy()
                            after.push(c.move)
                            after.push(c.reply)
                            _probs, win = model.predict(after, human_elo, human_elo)
                            return float(win)
                        choice = max(near, key=lambda c: (maia_value(c), c.cp))
        if (
            self.capture_probe
            and self.capture_probe_limit > 0
            and self.probe_engine is not None
            and not any(c.mate is not None and c.mate > 0 for c in ranked)
        ):
            best_capture = None
            checked = 0
            seen_moves = {c.move for c in ranked}
            for move in board.legal_moves:
                if move in seen_moves or not board.is_capture(move):
                    continue
                after = board.copy()
                after.push(move)
                infos = self.probe_engine.analyse(
                    after, chess.engine.Limit(depth=self.root_depth or 18), multipv=1
                )
                info = infos[0] if isinstance(infos, list) else infos
                score = info.get("score")
                if score is None:
                    continue
                pov = score.pov(chess.WHITE)
                mate = pov.mate()
                cp = pov.score()
                checked += 1
                if mate is not None and mate >= 0:
                    candidate = (move, mate, cp)
                    if best_capture is None or (mate, -(cp or 0)) < (
                        best_capture[1], -(best_capture[2] or 0)
                    ):
                        best_capture = candidate
                if checked >= self.capture_probe_limit:
                    break
            if best_capture is not None:
                move, mate, cp = best_capture
                choice = Choice(
                    move, mate, cp, None, root_best, (0, mate, -(cp or 0)),
                    branch="capture_probe",
                )

        if (
            self.oracle_engine is not None
            and board.fullmove_number >= self.oracle_after
            and board.turn == chess.WHITE
        ):
            limit = (
                chess.engine.Limit(time=self.oracle_ms / 1000.0)
                if self.oracle_ms
                else chess.engine.Limit(depth=self.oracle_depth)
            )
            info = oracle_root_info
            if info is None:
                infos = self.oracle_engine.analyse(board, limit, multipv=1)
                info = infos[0] if isinstance(infos, list) else infos
            score = info.get("score")
            pv = info.get("pv") or []
            if score is not None and pv:
                pov = score.pov(chess.WHITE)
                oracle_mate = pov.mate()
                if (
                    oracle_mate is not None
                    and oracle_mate >= 0
                    and pv[0] in board.legal_moves
                    and (choice.mate is None or oracle_mate < choice.mate)
                ):
                    choice = Choice(
                        pv[0], oracle_mate, pov.score(), None, choice.move,
                        (0, oracle_mate, -(pov.score() or 0)),
                        branch="oracle",
                    )

        if (
            self.force_move_sequence
            and board.turn == chess.WHITE
            and len(board.move_stack) // 2 < len(self.force_move_sequence)
        ):
            try:
                forced = chess.Move.from_uci(
                    self.force_move_sequence[len(board.move_stack) // 2]
                )
            except ValueError:
                forced = None
            if forced is not None and forced in board.legal_moves:
                choice = Choice(
                    forced, None, None, None, choice.move, (4, 0, 0),
                    branch="forced_sequence",
                )

        if self.force_first_move and not board.move_stack and not self.force_move_sequence:
            try:
                forced = chess.Move.from_uci(self.force_first_move)
            except ValueError:
                forced = None
            if forced is not None and forced in board.legal_moves:
                choice = Choice(
                    forced, None, None, None, choice.move, (4, 0, 0),
                    branch="forced_first",
                )

        probe_width = max(self.probe_multipv, self.multipv)
        if (
            (self.probe_depth or self.probe_multipv > self.multipv)
            and board.fullmove_number >= self.probe_after
            and not any(c.mate is not None and c.mate > 0 for c in ranked)
        ):
            probe = self._candidates(
                board,
                depth=self.probe_depth or self.root_depth,
                multipv=probe_width,
                engine=self.probe_engine,
            )
            mates = [
                (move, mate, cp)
                for move, mate, cp in probe
                if mate is not None
                and mate >= 0
                and (not self.probe_max_mate or mate <= self.probe_max_mate)
            ]
            if mates:
                move, mate, cp = min(
                    mates, key=lambda item: (item[1], -(item[2] or 0))
                )
                choice = Choice(
                    move,
                    mate,
                    cp,
                    None,
                    root_best,
                    (0, mate, -(cp or 0)),
                    branch="probe_mate",
                )

        self.last_trace = {
            "candidates": [
                {"move": move.uci(), "mate": mate, "cp": cp}
                for move, mate, cp in candidates
            ],
            "ranked": [
                {
                    "move": c.move.uci(),
                    "branch": c.branch,
                    "rank": list(c.rank),
                    "mate": c.mate,
                    "cp": c.cp,
                    "reply": c.reply.uci() if c.reply else None,
                    "policy": round(c.policy, 6),
                    "choice_points": c.choice_points,
                }
                for c in ranked
            ],
            "chosen": choice.move.uci(),
            "branch": choice.branch,
            "mode": {
                "weighted_top_k": self.weighted_top_k,
                "minimax_replies": self.minimax_replies,
                "policy_scaled_threshold": self.policy_scaled_threshold,
                "policy_consistent_override": self.policy_consistent_override,
                "trap_only_override": self.trap_only_override,
                "check_candidate": self.check_candidate,
                "capture_candidate": self.capture_candidate,
                "capture_probe": self.capture_probe,
                "capture_probe_limit": self.capture_probe_limit,
                "confinement_tiebreak": self.confinement_tiebreak,
                "confinement_gap": self.confinement_gap,
                "maia_value_tiebreak": self.maia_value_tiebreak,
                "maia_value_gap": self.maia_value_gap,
                "force_first_move": self.force_first_move,
                "force_move_sequence": self.force_move_sequence,
                "oracle_path": self.oracle_path,
                "oracle_depth": self.oracle_depth,
                "oracle_ms": self.oracle_ms,
                "oracle_after": self.oracle_after,
                "oracle_candidate": self.oracle_candidate,
                "leaf_engine_path": self.leaf_engine_path,
                "maia_candidate_limit": self.maia_candidate_limit,
                "speed_to_mate": self.speed_to_mate,
                "prefer_forced_mate": self.prefer_forced_mate,
                "trap_candidate": self.trap_candidate,
                "probe_depth": self.probe_depth,
                "probe_after": self.probe_after,
                "probe_multipv": self.probe_multipv,
                "probe_max_mate": self.probe_max_mate,
            },
        }
        return choice
