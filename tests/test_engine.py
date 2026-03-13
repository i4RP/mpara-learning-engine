"""Tests for the pattern learning engine."""

import json
from mpara_learning_engine import PatternEngine, TapRecord, LearnedPattern


def _make_taps(specs: list[tuple[int, int, float, str]]) -> list[TapRecord]:
    """Helper to create TapRecord list from (row, col, multiplier, result) tuples."""
    return [
        TapRecord(
            grid_row=row,
            grid_col=col,
            price_at_tap=2100.0,
            multiplier=mult,
            result=result,
        )
        for row, col, mult, result in specs
    ]


class TestPatternEngine:
    """Test suite for PatternEngine.analyze()."""

    def test_empty_history_returns_none(self):
        engine = PatternEngine()
        assert engine.analyze([]) is None

    def test_single_win_tap(self):
        engine = PatternEngine()
        taps = _make_taps([(0, 2, 1.2, "win")])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert pattern.total_taps == 1
        assert pattern.total_wins == 1
        assert pattern.win_rate == 100.0
        assert pattern.avg_multiplier == 1.2
        assert pattern.avg_win_multiplier == 1.2

    def test_single_loss_tap(self):
        engine = PatternEngine()
        taps = _make_taps([(0, 2, 1.5, "loss")])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert pattern.total_taps == 1
        assert pattern.total_wins == 0
        assert pattern.win_rate == 0.0

    def test_mixed_results(self):
        engine = PatternEngine()
        taps = _make_taps([
            (0, 2, 1.2, "win"),
            (0, 2, 1.2, "loss"),
            (1, 3, 1.5, "win"),
            (1, 3, 1.5, "loss"),
        ])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert pattern.total_taps == 4
        assert pattern.total_wins == 2
        assert pattern.win_rate == 50.0

    def test_aggressive_strategy(self):
        engine = PatternEngine()
        taps = _make_taps([
            (3, 5, 1.8, "win"),
            (4, 6, 2.0, "win"),
            (2, 4, 1.5, "loss"),
        ])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert pattern.strategy == "aggressive"

    def test_conservative_strategy(self):
        engine = PatternEngine()
        taps = _make_taps([
            (0, 0, 1.0, "win"),
            (0, 1, 1.0, "win"),
            (0, 0, 1.1, "loss"),
        ])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert pattern.strategy == "conservative"

    def test_balanced_strategy(self):
        engine = PatternEngine()
        taps = _make_taps([
            (0, 2, 1.2, "win"),
            (1, 3, 1.3, "win"),
            (0, 2, 1.2, "loss"),
        ])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert pattern.strategy == "balanced"

    def test_preferred_positions_sorted_by_win_rate(self):
        engine = PatternEngine()
        taps = _make_taps([
            (0, 0, 1.0, "win"),
            (0, 0, 1.0, "win"),
            (0, 0, 1.0, "loss"),  # position 0,0 = 66.7% win rate
            (1, 1, 1.2, "win"),
            (1, 1, 1.2, "win"),   # position 1,1 = 100% win rate
        ])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert len(pattern.preferred_positions) == 2
        assert pattern.preferred_positions[0].position == "1,1"
        assert pattern.preferred_positions[0].win_rate == 100.0
        assert pattern.preferred_positions[1].position == "0,0"

    def test_max_preferred_positions(self):
        engine = PatternEngine(max_preferred_positions=3)
        taps = _make_taps([
            (r, c, 1.0, "win") for r in range(5) for c in range(1)
        ])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert len(pattern.preferred_positions) <= 3

    def test_row_weights(self):
        engine = PatternEngine()
        taps = _make_taps([
            (0, 0, 1.0, "win"),
            (0, 0, 1.0, "win"),
            (1, 0, 1.2, "loss"),
        ])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert "0" in pattern.row_weights
        assert pattern.row_weights["0"] > 0  # row 0 has wins
        assert pattern.row_weights.get("1", 0) == 0  # row 1 has no wins

    def test_col_weights(self):
        engine = PatternEngine()
        taps = _make_taps([
            (0, 0, 1.0, "win"),
            (0, 1, 1.0, "loss"),
            (0, 2, 1.2, "win"),
        ])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert "0" in pattern.col_weights
        assert "2" in pattern.col_weights
        assert pattern.col_weights["0"] > 0
        assert pattern.col_weights.get("1", 0) == 0

    def test_custom_thresholds(self):
        engine = PatternEngine(
            aggressive_threshold=2.0,
            conservative_threshold=0.5,
        )
        # avg_win_multiplier = 1.5, normally aggressive, but threshold is 2.0
        taps = _make_taps([
            (0, 0, 1.5, "win"),
            (0, 0, 1.5, "win"),
        ])
        pattern = engine.analyze(taps)

        assert pattern is not None
        assert pattern.strategy == "balanced"


class TestSelectPosition:
    """Test suite for PatternEngine.select_position()."""

    def test_select_from_pattern(self):
        engine = PatternEngine()
        taps = _make_taps([
            (0, 2, 1.2, "win"),
            (0, 2, 1.2, "win"),
            (1, 3, 1.5, "loss"),
        ])
        pattern = engine.analyze(taps)
        assert pattern is not None

        result = engine.select_position(pattern)
        assert result is not None
        row, col = result
        assert isinstance(row, int)
        assert isinstance(col, int)

    def test_select_returns_none_for_empty_positions(self):
        engine = PatternEngine()
        pattern = LearnedPattern(
            strategy="balanced",
            win_rate=0,
            avg_multiplier=1.0,
            avg_win_multiplier=1.0,
            preferred_positions=[],
            row_weights={},
            col_weights={},
            total_taps=0,
            total_wins=0,
        )
        assert engine.select_position(pattern) is None


class TestSerialization:
    """Test serialization / deserialization."""

    def test_tap_record_roundtrip(self):
        tap = TapRecord(
            grid_row=1, grid_col=2, price_at_tap=2100.5,
            multiplier=1.3, result="win", timestamp=1234567890,
        )
        d = tap.to_dict()
        restored = TapRecord.from_dict(d)
        assert restored.grid_row == tap.grid_row
        assert restored.grid_col == tap.grid_col
        assert restored.result == tap.result
        assert restored.timestamp == tap.timestamp

    def test_learned_pattern_roundtrip(self):
        engine = PatternEngine()
        taps = _make_taps([
            (0, 2, 1.2, "win"),
            (1, 3, 1.5, "loss"),
        ])
        pattern = engine.analyze(taps)
        assert pattern is not None

        d = pattern.to_dict()
        json_str = json.dumps(d)
        restored_dict = json.loads(json_str)
        restored = LearnedPattern.from_dict(restored_dict)

        assert restored.strategy == pattern.strategy
        assert restored.win_rate == pattern.win_rate
        assert restored.total_taps == pattern.total_taps
        assert len(restored.preferred_positions) == len(pattern.preferred_positions)
