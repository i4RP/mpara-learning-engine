"""
Core pattern learning engine.

Analyzes tap history data from grid-based prediction games
and generates learned patterns for automated play.

This module is framework-agnostic and has no external dependencies
beyond the Python standard library.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Literal


@dataclass
class TapRecord:
    """A single tap/bet record on the prediction grid.

    Attributes:
        grid_row: Row offset from the current price center.
                  Positive = above center, negative = below.
        grid_col: Column index (0 = nearest future slot).
        price_at_tap: The reference price (e.g. ETH/USD) when the tap was made.
        multiplier: The payout multiplier for this cell.
        result: Whether the tap resulted in a win or loss.
        timestamp: Unix timestamp in milliseconds (optional).
    """

    grid_row: int
    grid_col: int
    price_at_tap: float
    multiplier: float
    result: Literal["win", "loss"]
    timestamp: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "TapRecord":
        return cls(
            grid_row=int(data.get("grid_row", 0)),
            grid_col=int(data.get("grid_col", 0)),
            price_at_tap=float(data.get("price_at_tap", 0)),
            multiplier=float(data.get("multiplier", 1)),
            result=data.get("result", "loss"),
            timestamp=int(data["timestamp"]) if "timestamp" in data else None,
        )


@dataclass
class PositionStat:
    """Win/loss statistics for a specific grid position."""

    position: str  # "row,col"
    win_rate: float  # 0-100
    count: int

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class LearnedPattern:
    """The result of pattern analysis.

    Attributes:
        strategy: Detected play style - aggressive (high multipliers),
                  conservative (safe bets), or balanced.
        win_rate: Overall win percentage (0-100).
        avg_multiplier: Average multiplier across all taps.
        avg_win_multiplier: Average multiplier of winning taps only.
        preferred_positions: Top positions ranked by win rate and frequency.
        row_weights: Normalized preference weights per row (0-100).
        col_weights: Normalized preference weights per column (0-100).
        total_taps: Total number of taps analyzed.
        total_wins: Total number of winning taps.
    """

    strategy: Literal["aggressive", "balanced", "conservative"]
    win_rate: float
    avg_multiplier: float
    avg_win_multiplier: float
    preferred_positions: list[PositionStat]
    row_weights: dict[str, float]
    col_weights: dict[str, float]
    total_taps: int
    total_wins: int

    def to_dict(self) -> dict:
        d = asdict(self)
        d["preferred_positions"] = [p.to_dict() for p in self.preferred_positions]
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "LearnedPattern":
        positions = [
            PositionStat(**p) if isinstance(p, dict) else p
            for p in data.get("preferred_positions", [])
        ]
        return cls(
            strategy=data.get("strategy", "balanced"),
            win_rate=float(data.get("win_rate", 0)),
            avg_multiplier=float(data.get("avg_multiplier", 1)),
            avg_win_multiplier=float(data.get("avg_win_multiplier", 1)),
            preferred_positions=positions,
            row_weights={str(k): float(v) for k, v in data.get("row_weights", {}).items()},
            col_weights={str(k): float(v) for k, v in data.get("col_weights", {}).items()},
            total_taps=int(data.get("total_taps", 0)),
            total_wins=int(data.get("total_wins", 0)),
        )


class PatternEngine:
    """Tap pattern learning engine.

    Analyzes a list of TapRecord entries and produces a LearnedPattern
    describing the user's play style, preferred positions, and
    row/column weights.

    Example::

        engine = PatternEngine()
        taps = [
            TapRecord(grid_row=0, grid_col=2, price_at_tap=2100.0,
                      multiplier=1.2, result="win"),
            TapRecord(grid_row=1, grid_col=3, price_at_tap=2101.5,
                      multiplier=1.5, result="loss"),
            # ... more taps
        ]
        pattern = engine.analyze(taps)
        print(pattern.strategy)        # "balanced"
        print(pattern.win_rate)        # 50.0
        print(pattern.preferred_positions)

    The engine is stateless - call ``analyze()`` with the full tap history
    each time you want an updated pattern.
    """

    # Strategy thresholds (override via subclass or constructor)
    AGGRESSIVE_THRESHOLD: float = 1.4
    CONSERVATIVE_THRESHOLD: float = 1.1
    MAX_PREFERRED_POSITIONS: int = 10

    def __init__(
        self,
        *,
        aggressive_threshold: float | None = None,
        conservative_threshold: float | None = None,
        max_preferred_positions: int | None = None,
    ):
        """Create a new PatternEngine.

        Args:
            aggressive_threshold: Minimum avg win multiplier to classify as
                                  aggressive strategy. Default 1.4.
            conservative_threshold: Maximum avg win multiplier to classify as
                                    conservative strategy. Default 1.1.
            max_preferred_positions: How many top positions to include in the
                                     learned pattern. Default 10.
        """
        if aggressive_threshold is not None:
            self.AGGRESSIVE_THRESHOLD = aggressive_threshold
        if conservative_threshold is not None:
            self.CONSERVATIVE_THRESHOLD = conservative_threshold
        if max_preferred_positions is not None:
            self.MAX_PREFERRED_POSITIONS = max_preferred_positions

    def analyze(self, tap_history: list[TapRecord]) -> LearnedPattern | None:
        """Analyze tap history and return a learned pattern.

        Args:
            tap_history: List of TapRecord entries to analyze.
                         Must contain at least one entry.

        Returns:
            A LearnedPattern describing the user's play style,
            or None if tap_history is empty.
        """
        if not tap_history:
            return None

        total = len(tap_history)
        wins = [t for t in tap_history if t.result == "win"]

        # ---- Row preference (which price bands the user prefers) ----
        row_counts: dict[int, int] = {}
        row_wins: dict[int, int] = {}
        for t in tap_history:
            row_counts[t.grid_row] = row_counts.get(t.grid_row, 0) + 1
            if t.result == "win":
                row_wins[t.grid_row] = row_wins.get(t.grid_row, 0) + 1

        # ---- Column preference (timing) ----
        col_counts: dict[int, int] = {}
        col_wins: dict[int, int] = {}
        for t in tap_history:
            col_counts[t.grid_col] = col_counts.get(t.grid_col, 0) + 1
            if t.result == "win":
                col_wins[t.grid_col] = col_wins.get(t.grid_col, 0) + 1

        # ---- Multiplier analysis ----
        multipliers = [t.multiplier for t in tap_history]
        avg_multiplier = sum(multipliers) / len(multipliers)
        win_multipliers = [t.multiplier for t in wins]
        avg_win_multiplier = (
            sum(win_multipliers) / len(win_multipliers) if win_multipliers else 1.0
        )

        # ---- Win rate ----
        win_rate = len(wins) / total * 100

        # ---- Strategy classification ----
        strategy = self._classify_strategy(avg_win_multiplier)

        # ---- Position statistics ----
        preferred_positions = self._compute_position_stats(tap_history)

        # ---- Row weights ----
        row_weights = self._compute_axis_weights(row_counts, row_wins)

        # ---- Column weights ----
        col_weights = self._compute_axis_weights(col_counts, col_wins)

        return LearnedPattern(
            strategy=strategy,
            win_rate=round(win_rate, 1),
            avg_multiplier=round(avg_multiplier, 2),
            avg_win_multiplier=round(avg_win_multiplier, 2),
            preferred_positions=preferred_positions,
            row_weights=row_weights,
            col_weights=col_weights,
            total_taps=total,
            total_wins=len(wins),
        )

    def _classify_strategy(
        self, avg_win_multiplier: float
    ) -> Literal["aggressive", "balanced", "conservative"]:
        """Classify play strategy based on average winning multiplier."""
        if avg_win_multiplier >= self.AGGRESSIVE_THRESHOLD:
            return "aggressive"
        elif avg_win_multiplier <= self.CONSERVATIVE_THRESHOLD:
            return "conservative"
        return "balanced"

    def _compute_position_stats(
        self, tap_history: list[TapRecord]
    ) -> list[PositionStat]:
        """Compute per-position win rate and rank by performance."""
        position_data: dict[str, dict[str, int]] = {}
        for t in tap_history:
            pos = f"{t.grid_row},{t.grid_col}"
            if pos not in position_data:
                position_data[pos] = {"total": 0, "wins": 0}
            position_data[pos]["total"] += 1
            if t.result == "win":
                position_data[pos]["wins"] += 1

        stats: list[PositionStat] = []
        for pos, data in position_data.items():
            wr = data["wins"] / data["total"] * 100 if data["total"] > 0 else 0
            stats.append(
                PositionStat(
                    position=pos,
                    win_rate=round(wr, 1),
                    count=data["total"],
                )
            )

        # Sort by win rate descending, then by count descending
        stats.sort(key=lambda x: (x.win_rate, x.count), reverse=True)
        return stats[: self.MAX_PREFERRED_POSITIONS]

    def _compute_axis_weights(
        self,
        counts: dict[int, int],
        wins: dict[int, int],
    ) -> dict[str, float]:
        """Compute normalized weights for an axis (row or column).

        Weight = (frequency / max_frequency) * win_rate * 100

        Higher weight means the user both frequently taps this
        position AND wins there.
        """
        if not counts:
            return {}
        max_count = max(counts.values())
        weights: dict[str, float] = {}
        for key, count in counts.items():
            wr = wins.get(key, 0) / count if count > 0 else 0
            weights[str(key)] = round(count / max_count * wr * 100, 1)
        return weights

    def select_position(
        self, pattern: LearnedPattern
    ) -> tuple[int, int] | None:
        """Select a grid position for auto-play using weighted random.

        Uses the learned pattern's preferred_positions with weights
        based on win_rate * count. Returns (row, col) or None if
        no positions are available.

        This is a convenience method - you can implement your own
        selection strategy using the pattern data directly.
        """
        import random

        positions = pattern.preferred_positions
        if not positions:
            return None

        total_weight = sum(p.win_rate * p.count for p in positions)
        if total_weight <= 0:
            # Fall back to uniform random
            chosen = random.choice(positions)
        else:
            roll = random.random() * total_weight
            chosen = positions[0]
            for p in positions:
                roll -= p.win_rate * p.count
                if roll <= 0:
                    chosen = p
                    break

        parts = chosen.position.split(",")
        row = int(parts[0]) if len(parts) > 0 else 0
        col = int(parts[1]) if len(parts) > 1 else 0
        return (row, col)
