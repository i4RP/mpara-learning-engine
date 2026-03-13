# Contributing to mpara-learning-engine

Thank you for your interest in contributing! This document provides guidelines for contributing to this project.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR_USERNAME/mpara-learning-engine.git`
3. Install in development mode: `pip install -e .`
4. Run tests: `pytest`

## Development Setup

```bash
git clone https://github.com/i4RP/mpara-learning-engine.git
cd mpara-learning-engine
pip install -e .
pip install pytest
pytest
```

## How to Contribute

### Reporting Issues

- Use GitHub Issues to report bugs or suggest features
- Include sample tap data and expected output when reporting bugs
- For feature requests, describe the use case and expected behavior

### Submitting Changes

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make your changes
3. Add tests for new functionality
4. Run `pytest` and ensure all tests pass
5. Commit with clear messages: `git commit -m "feat: add streak detection"`
6. Push and create a Pull Request

### Code Style

- Follow PEP 8
- Use type hints for all public functions
- Add docstrings (Google style) for all public classes and methods
- Keep the engine dependency-free (stdlib only for core module)

### Adding New Analysis Features

The main extension point is the `PatternEngine` class. To add a new analysis feature:

1. Add any new data fields to `LearnedPattern`
2. Add computation logic as a private method on `PatternEngine`
3. Call it from `analyze()`
4. Add tests in `tests/test_engine.py`

Example:

```python
class PatternEngine:
    def _compute_streak_data(self, tap_history: list[TapRecord]) -> dict:
        """Detect win/loss streaks in tap history."""
        # Your implementation here
        ...
    
    def analyze(self, tap_history: list[TapRecord]) -> LearnedPattern | None:
        # ... existing code ...
        streak_data = self._compute_streak_data(tap_history)
        # Include in pattern
        ...
```

### Adding New Selection Strategies

To implement alternative position selection:

```python
class MyCustomEngine(PatternEngine):
    def select_position(self, pattern: LearnedPattern) -> tuple[int, int] | None:
        # Your custom selection logic
        ...
```

## Areas for Improvement

Here are some ideas for contributions:

### Analysis Enhancements
- **Temporal weighting**: Give more weight to recent taps (exponential decay)
- **Streak detection**: Identify hot/cold streaks and adjust strategy
- **Session analysis**: Detect performance changes within a session
- **Volatility awareness**: Factor in price volatility when analyzing positions

### Selection Strategies
- **Multi-armed bandit**: Explore/exploit balance for position selection
- **Kelly criterion**: Optimal bet sizing based on win rate and multiplier
- **Ensemble methods**: Combine multiple strategies for more robust selection

### Tooling
- **Visualization**: Matplotlib/Plotly heatmaps for pattern analysis
- **CLI tool**: Command-line interface for analyzing tap data files
- **Benchmarking**: Framework for comparing different strategies

## Commit Message Format

Use [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `test:` Adding or updating tests
- `refactor:` Code refactoring

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
