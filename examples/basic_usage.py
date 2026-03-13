"""
Basic usage example for mpara-learning-engine.

This example shows how to:
1. Create tap records from game data
2. Analyze patterns using the engine
3. Use the learned pattern for auto-play position selection
"""

from mpara_learning_engine import PatternEngine, TapRecord


def main():
    # 1. Create some sample tap records
    taps = [
        TapRecord(grid_row=0, grid_col=2, price_at_tap=2100.0, multiplier=1.2, result="win"),
        TapRecord(grid_row=0, grid_col=2, price_at_tap=2101.5, multiplier=1.2, result="win"),
        TapRecord(grid_row=0, grid_col=3, price_at_tap=2099.0, multiplier=1.3, result="loss"),
        TapRecord(grid_row=1, grid_col=1, price_at_tap=2102.0, multiplier=1.1, result="win"),
        TapRecord(grid_row=1, grid_col=1, price_at_tap=2103.5, multiplier=1.1, result="loss"),
        TapRecord(grid_row=-1, grid_col=4, price_at_tap=2098.0, multiplier=1.5, result="win"),
        TapRecord(grid_row=0, grid_col=2, price_at_tap=2100.5, multiplier=1.2, result="win"),
        TapRecord(grid_row=2, grid_col=5, price_at_tap=2097.0, multiplier=1.7, result="loss"),
        TapRecord(grid_row=0, grid_col=2, price_at_tap=2101.0, multiplier=1.2, result="loss"),
        TapRecord(grid_row=1, grid_col=1, price_at_tap=2100.0, multiplier=1.1, result="win"),
    ]

    # 2. Analyze the pattern
    engine = PatternEngine()
    pattern = engine.analyze(taps)

    if pattern is None:
        print("No pattern found (empty history)")
        return

    # 3. Print results
    print(f"Strategy:          {pattern.strategy}")
    print(f"Win Rate:          {pattern.win_rate}%")
    print(f"Avg Multiplier:    {pattern.avg_multiplier}x")
    print(f"Avg Win Mult:      {pattern.avg_win_multiplier}x")
    print(f"Total Taps:        {pattern.total_taps}")
    print(f"Total Wins:        {pattern.total_wins}")
    print()

    print("Preferred Positions (top by win rate):")
    for p in pattern.preferred_positions:
        print(f"  Position {p.position:>6s}  |  Win Rate: {p.win_rate:5.1f}%  |  Count: {p.count}")
    print()

    print("Row Weights:")
    for row, weight in sorted(pattern.row_weights.items(), key=lambda x: x[1], reverse=True):
        print(f"  Row {row:>3s}: {weight:5.1f}")
    print()

    print("Col Weights:")
    for col, weight in sorted(pattern.col_weights.items(), key=lambda x: x[1], reverse=True):
        print(f"  Col {col:>3s}: {weight:5.1f}")
    print()

    # 4. Auto-play: select a position based on the pattern
    print("Auto-play position selection (5 rounds):")
    for i in range(5):
        pos = engine.select_position(pattern)
        if pos:
            row, col = pos
            print(f"  Round {i + 1}: row={row}, col={col}")
        else:
            print(f"  Round {i + 1}: no position available")


if __name__ == "__main__":
    main()
