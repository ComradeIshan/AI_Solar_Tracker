# =============================================================================
# sensor_ai.py — LDR Sensor Analysis & Rotation Angle Suggestion
# =============================================================================
# Analyses 4-quadrant LDR readings to compute light imbalance and suggest
# a corrective rotation angle for the solar panel servo/stepper motor.
# =============================================================================
 
from config import IMBALANCE_THRESHOLD, ANGLE_MIN, ANGLE_MAX, ANGLE_STEP
from logger import get_logger
 
log = get_logger("SensorAI")
 
 
def analyze_ldr(ldr_data: dict) -> dict:
    """
    Main entry point: analyse LDR dict and return angle suggestion + metadata.
 
    Args:
        ldr_data: dict with keys top_left, top_right, bottom_left, bottom_right.
 
    Returns:
        dict with:
            suggested_angle   – degrees to rotate (negative=left, positive=right)
            horizontal_imbal  – raw horizontal light imbalance
            vertical_imbal    – raw vertical light imbalance
            dominant_quadrant – which quadrant is brightest
            action            – human-readable action string
            confidence        – 0.0..1.0
    """
    try:
        tl = float(ldr_data.get("top_left", 0))
        tr = float(ldr_data.get("top_right", 0))
        bl = float(ldr_data.get("bottom_left", 0))
        br = float(ldr_data.get("bottom_right", 0))
    except (TypeError, ValueError) as e:
        log.error(f"[SensorAI] Bad LDR data: {e}")
        return _fallback_result()
 
    # ── Imbalance calculations ─────────────────────────────────────────────────
    left_avg  = (tl + bl) / 2.0
    right_avg = (tr + br) / 2.0
    top_avg   = (tl + tr) / 2.0
    bot_avg   = (bl + br) / 2.0
 
    horizontal_imbal = right_avg - left_avg   # + means right is brighter → rotate right
    vertical_imbal   = top_avg   - bot_avg    # + means top is brighter
 
    # ── Dominant quadrant ─────────────────────────────────────────────────────
    quadrant_map = {
        "top_left": tl, "top_right": tr,
        "bottom_left": bl, "bottom_right": br,
    }
    dominant_quadrant = max(quadrant_map, key=quadrant_map.__getitem__)
 
    # ── Angle suggestion ──────────────────────────────────────────────────────
    suggested_angle, action = _compute_angle(horizontal_imbal)
 
    # ── Confidence: higher imbalance = more certain ────────────────────────────
    max_possible_imbal = 4095.0
    confidence = min(abs(horizontal_imbal) / max_possible_imbal * 3.0, 1.0)
 
    result = {
        "suggested_angle":   suggested_angle,
        "horizontal_imbal":  round(horizontal_imbal, 1),
        "vertical_imbal":    round(vertical_imbal, 1),
        "dominant_quadrant": dominant_quadrant,
        "ldr_values":        {"tl": tl, "tr": tr, "bl": bl, "br": br},
        "action":            action,
        "confidence":        round(confidence, 3),
    }
    log.info(
        f"[SensorAI] H_imbal={horizontal_imbal:.0f} | "
        f"angle={suggested_angle}° | {action} | conf={confidence:.2f}"
    )
    return result
 
 
# ── Angle computation ─────────────────────────────────────────────────────────
 
def _compute_angle(horizontal_imbal: float) -> tuple[float, str]:
    """
    Convert horizontal light imbalance to a rotation angle suggestion.
 
    Strategy:
      - If imbalance < threshold → hold position (sun is centred enough)
      - Otherwise → scale imbalance logarithmically to angle range
    """
    if abs(horizontal_imbal) < IMBALANCE_THRESHOLD:
        return 0.0, "hold_position — light is balanced"
 
    # Proportional mapping: map imbalance [threshold..4095] → [STEP..MAX]
    clipped = max(-4095.0, min(4095.0, horizontal_imbal))
    ratio   = (abs(clipped) - IMBALANCE_THRESHOLD) / (4095.0 - IMBALANCE_THRESHOLD)
 
    # Non-linear (sqrt) mapping gives finer control near centre
    import math
    scaled_angle = ANGLE_STEP + math.sqrt(ratio) * (ANGLE_MAX - ANGLE_STEP)
    scaled_angle = round(scaled_angle / ANGLE_STEP) * ANGLE_STEP   # snap to step grid
    scaled_angle = max(ANGLE_STEP, min(ANGLE_MAX, scaled_angle))
 
    if horizontal_imbal > 0:
        action = f"rotate_right — right sensors brighter by {abs(horizontal_imbal):.0f} ADC units"
        return float(scaled_angle), action
    else:
        action = f"rotate_left — left sensors brighter by {abs(horizontal_imbal):.0f} ADC units"
        return float(-scaled_angle), action
 
 
def _fallback_result() -> dict:
    return {
        "suggested_angle":   0.0,
        "horizontal_imbal":  0.0,
        "vertical_imbal":    0.0,
        "dominant_quadrant": "unknown",
        "ldr_values":        {},
        "action":            "hold_position — sensor data unavailable",
        "confidence":        0.0,
    }