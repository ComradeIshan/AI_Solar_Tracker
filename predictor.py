# =============================================================================
# predictor.py — Power Output Predictor + Plot Generator
# =============================================================================
# Maintains a rolling history buffer of power readings and uses linear
# regression to project future output.  Generates a Matplotlib figure
# that the Streamlit dashboard can display directly.
# =============================================================================
 
import math
from collections import deque
from datetime import datetime
from typing import Optional
from config import POWER_HISTORY_BUFFER, PREDICTION_HORIZON
from logger import get_logger
 
log = get_logger("Predictor")
 
 
class PowerPredictor:
    """
    Stateful predictor.  Instantiate once in main.py and share across cycles.
    """
 
    def __init__(self):
        self._history: deque = deque(maxlen=POWER_HISTORY_BUFFER)
        self._timestamps: deque = deque(maxlen=POWER_HISTORY_BUFFER)
        log.info(f"[Predictor] Initialised (buffer={POWER_HISTORY_BUFFER}, horizon={PREDICTION_HORIZON})")
 
    # ── Public API ─────────────────────────────────────────────────────────────
 
    def update(self, power_reading: dict) -> None:
        """Append a new power reading to the history buffer."""
        try:
            w = float(power_reading["power_w"])
            self._history.append(w)
            self._timestamps.append(datetime.utcnow())
            log.debug(f"[Predictor] Recorded {w:.2f} W  (buffer={len(self._history)})")
        except (KeyError, TypeError, ValueError) as e:
            log.warning(f"[Predictor] Could not store power reading: {e}")
 
    def predict(self) -> dict:
        """
        Run prediction on the current buffer.
 
        Returns:
            dict with current_power, trend, predicted_next_w, predicted_values,
                      avg_power, peak_power, efficiency_pct, message
        """
        n = len(self._history)
 
        if n < 3:
            return _not_enough_data(n)
 
        history_list = list(self._history)
        current_power = history_list[-1]
        avg_power     = sum(history_list) / n
        peak_power    = max(history_list)
 
        # ── Linear regression ─────────────────────────────────────────────────
        slope, intercept = _linear_regression(history_list)
 
        # Project PREDICTION_HORIZON steps ahead
        predicted_values = [
            max(0.0, round(intercept + slope * (n + i), 3))
            for i in range(1, PREDICTION_HORIZON + 1)
        ]
        predicted_next = predicted_values[0]
 
        # ── Trend label ───────────────────────────────────────────────────────
        if abs(slope) < 0.02:
            trend = "stable"
        elif slope > 0:
            trend = "rising"
        else:
            trend = "falling"
 
        efficiency_pct = round((current_power / max(peak_power, 0.001)) * 100, 1)
 
        result = {
            "current_power_w":   round(current_power, 3),
            "predicted_next_w":  predicted_next,
            "predicted_values":  predicted_values,
            "trend":             trend,
            "slope":             round(slope, 4),
            "avg_power_w":       round(avg_power, 3),
            "peak_power_w":      round(peak_power, 3),
            "efficiency_pct":    efficiency_pct,
            "history":           history_list,
            "buffer_size":       n,
            "message":           f"Power is {trend}. Predicted next: {predicted_next:.2f} W",
        }
        log.info(
            f"[Predictor] {current_power:.2f}W | trend={trend} | "
            f"next={predicted_next:.2f}W | eff={efficiency_pct}%"
        )
        return result
 
    def build_figure(self, prediction: dict):
        """
        Generate and return a Matplotlib Figure for Streamlit.
        Returns None if data is insufficient or Matplotlib unavailable.
        """
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import matplotlib.patches as mpatches
            import numpy as np
        except ImportError:
            log.warning("[Predictor] Matplotlib not installed — skipping plot")
            return None
 
        if prediction.get("buffer_size", 0) < 3:
            return None
 
        history  = prediction["history"]
        forecast = prediction["predicted_values"]
        n        = len(history)
 
        x_hist  = list(range(n))
        x_fore  = list(range(n, n + len(forecast)))
 
        fig, ax = plt.subplots(figsize=(8, 3))
        fig.patch.set_facecolor("#0d1117")
        ax.set_facecolor("#161b22")
 
        # History line
        ax.plot(x_hist, history, color="#58a6ff", linewidth=2, label="Measured")
        ax.fill_between(x_hist, history, alpha=0.15, color="#58a6ff")
 
        # Forecast line
        ax.plot(x_fore, forecast, color="#f78166", linewidth=2,
                linestyle="--", label="Forecast")
        ax.fill_between(x_fore, forecast, alpha=0.12, color="#f78166")
 
        # Trend annotation
        trend_color = {"rising": "#3fb950", "falling": "#f85149", "stable": "#d29922"}
        ax.axhline(
            prediction["avg_power_w"],
            color="#d29922", linewidth=1, linestyle=":",
            label=f"Avg {prediction['avg_power_w']:.1f} W",
        )
 
        ax.set_xlabel("Sample index", color="#8b949e", fontsize=9)
        ax.set_ylabel("Power (W)", color="#8b949e", fontsize=9)
        ax.set_title(
            f"Power Prediction  |  Trend: {prediction['trend'].upper()}",
            color="#e6edf3", fontsize=11, fontweight="bold",
        )
        ax.tick_params(colors="#8b949e")
        for spine in ax.spines.values():
            spine.set_edgecolor("#30363d")
        ax.legend(
            facecolor="#21262d", edgecolor="#30363d",
            labelcolor="#e6edf3", fontsize=8,
        )
        fig.tight_layout()
        return fig
 
 
# ── Pure-function helpers ──────────────────────────────────────────────────────
 
def _linear_regression(values: list) -> tuple[float, float]:
    """Least-squares linear regression. Returns (slope, intercept)."""
    n = len(values)
    xs = list(range(n))
    mean_x = sum(xs) / n
    mean_y = sum(values) / n
    num   = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, values))
    denom = sum((x - mean_x) ** 2 for x in xs) or 1e-9
    slope = num / denom
    intercept = mean_y - slope * mean_x
    return slope, intercept
 
 
def _not_enough_data(n: int) -> dict:
    return {
        "current_power_w":   0.0,
        "predicted_next_w":  0.0,
        "predicted_values":  [],
        "trend":             "unknown",
        "slope":             0.0,
        "avg_power_w":       0.0,
        "peak_power_w":      0.0,
        "efficiency_pct":    0.0,
        "history":           [],
        "buffer_size":       n,
        "message":           f"Collecting data… ({n}/{POWER_HISTORY_BUFFER} samples)",
    }