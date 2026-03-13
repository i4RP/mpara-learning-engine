"""
mpara-learning-engine - Tap Pattern Learning Engine for Grid-Based Games

Analyzes user tap patterns on a price-prediction grid and generates
learned strategies for automated play.
"""

from .engine import PatternEngine, TapRecord, LearnedPattern

__version__ = "0.1.0"
__all__ = ["PatternEngine", "TapRecord", "LearnedPattern"]
