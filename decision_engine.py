# =============================================================================
# decision_engine.py — Decision Fusion Engine
# =============================================================================
# Fuses outputs from image_ai, sensor_ai, and predictor to produce a single
# final rotation angle with weighted confidence and human-readable reasoning.
# =============================================================================
 
from config import ANGLE_MIN, ANGLE_MAX, ANGLE_STEP
from logger import get_logger
 
log = get_logger("DecisionEngine")
 
# ── Fusion weights (must sum to 1.0) ─────────────────────────────────────────
WEIGHT_VISION  = 0.45   # Claude Vision has strong spatial context
WEIGHT_SENSOR  = 0.40   # LDR sensors are ground-truth light data
WEIGHT_PREDICT = 0.15   # predictor adds a small trend-based nudge
 
 
def fuse_decision(
    image_result:  dict,
    sensor_result: dict,
    prediction:    dict,
    current_angle: float = 0.0,
) -> dict:
    """
    Combine all AI module outputs into a final actionable decision.
 
    Args:
        image_result:  Output of image_ai.analyze_image()
        sensor_result: Output of sensor_ai.analyze_ldr()
        prediction:    Output of predictor.PowerPredictor.predict()
        current_angle: Current physical panel angle (for clamping)
 
    Returns:
        dict with final_angle, delta_angle, confidence, reasoning, action_label
    """
 
    # ── 1. Extract angle votes from each module ────────────────────────────────
    vision_angle  = _vision_to_angle(image_result)
    sensor_angle  = sensor_result.get("suggested_angle", 0.0)
    predict_nudge = _predict_nudge(prediction)
 
    vision_conf  = float(image_result.get("confidence", 0.0))
    sensor_conf  = float(sensor_result.get("confidence", 0.0))
    predict_conf = 0.3 if prediction.get("buffer_size", 0) >= 10 else 0.0
 
    # ── 2. Weighted fusion ────────────────────────────────────────────────────
    # If a source has zero confidence, redistribute its weight proportionally
    sources = [
        (vision_angle,  vision_conf,  WEIGHT_VISION),
        (sensor_angle,  sensor_conf,  WEIGHT_SENSOR),
        (predict_nudge, predict_conf, WEIGHT_PREDICT),
    ]
    total_weight = sum(w for _, c, w in sources if c > 0)
    if total_weight < 1e-6:
        total_weight = 1.0  # avoid division by zero
 
    fused_angle = 0.0
    for angle, conf, weight in sources:
        effective_weight = (weight / total_weight) * conf if conf > 0 else 0.0
        fused_angle += angle * effective_weight
 
    # ── 3. Snap to step grid and clamp ────────────────────────────────────────
    fused_angle = round(fused_angle / ANGLE_STEP) * ANGLE_STEP
    fused_angle = max(ANGLE_MIN, min(ANGLE_MAX, fused_angle))
 
    # ── 4. Dead-band: don't move if change is tiny ────────────────────────────
    delta = fused_angle - current_angle
    if abs(delta) < ANGLE_STEP:
        fused_angle = current_angle
        delta = 0.0
        action_label = "hold_position"
    elif delta > 0:
        action_label = "rotate_right"
    else:
        action_label = "rotate_left"
 
    # ── 5. Aggregate confidence ───────────────────────────────────────────────
    active_confs = [c for _, c, _ in sources if c > 0]
    agg_confidence = round(sum(active_confs) / max(len(active_confs), 1), 3)
 
    # ── 6. Reasoning text ─────────────────────────────────────────────────────
    reasoning = _build_reasoning(
        image_result, sensor_result, prediction,
        vision_angle, sensor_angle, predict_nudge,
        fused_angle, action_label,
    )
 
    result = {
        "final_angle":    round(fused_angle, 1),
        "delta_angle":    round(delta, 1),
        "action_label":   action_label,
        "confidence":     agg_confidence,
        "reasoning":      reasoning,
        "votes": {
            "vision_angle":   round(vision_angle, 1),
            "sensor_angle":   round(sensor_angle, 1),
            "predict_nudge":  round(predict_nudge, 1),
        },
        "weights": {
            "vision":  WEIGHT_VISION,
            "sensor":  WEIGHT_SENSOR,
            "predict": WEIGHT_PREDICT,
        },
    }
    log.info(
        f"[Decision] action={action_label} | angle={fused_angle}° "
        f"(Δ{delta:+.1f}°) | conf={agg_confidence:.2f}"
    )
    return result
 
 
# ── Private helpers ───────────────────────────────────────────────────────────
 
def _vision_to_angle(image_result: dict) -> float:
    """Convert image_ai output to a numeric angle vote."""
    if not image_result.get("sun_detected"):
        return 0.0
 
    action = image_result.get("recommended_action", "hold_position")
    if action == "return_to_center":
        return 0.0
 
    hint = image_result.get("sun_position", {}).get("angle_hint")
    if hint is not None:
        try:
            return float(hint)
        except (TypeError, ValueError):
            pass
 
    # Fallback from horizontal label
    horizontal = image_result.get("sun_position", {}).get("horizontal", "center")
    return {"left": -30.0, "center": 0.0, "right": 30.0}.get(horizontal, 0.0)
 
 
def _predict_nudge(prediction: dict) -> float:
    """Translate power trend into a small directional nudge."""
    trend = prediction.get("trend", "stable")
    return {"rising": 0.0, "stable": 0.0, "falling": 5.0, "unknown": 0.0}.get(trend, 0.0)
 
 
def _build_reasoning(
    img, sen, pred,
    v_ang, s_ang, p_nudge,
    final_angle, action,
) -> str:
    lines = []
 
    # Vision
    sun  = "☀️ Sun detected" if img.get("sun_detected") else "🌑 Sun not detected"
    cc   = img.get("cloud_cover", "unknown")
    conf = img.get("confidence", 0)
    lines.append(f"{sun} | Cloud cover: {cc} | Vision confidence: {conf:.0%}")
    if img.get("cloud_blocking_sun"):
        lines.append("⛅ Cloud is currently blocking the sun — reduced tracking priority.")
 
    # Sensor
    h_imbal = sen.get("horizontal_imbal", 0)
    lines.append(
        f"📡 LDR horizontal imbalance: {h_imbal:+.0f} ADC units "
        f"(dominant: {sen.get('dominant_quadrant', '?')})"
    )
    lines.append(f"   Sensor vote: {s_ang:+.1f}°  |  Vision vote: {v_ang:+.1f}°  |  Predictor nudge: {p_nudge:+.1f}°")
 
    # Prediction
    trend = pred.get("trend", "unknown")
    pw    = pred.get("current_power_w", 0)
    nxt   = pred.get("predicted_next_w", 0)
    lines.append(f"⚡ Power: {pw:.2f} W  |  Trend: {trend}  |  Predicted next: {nxt:.2f} W")
 
    # Final
    arrow = "➡️" if action == "rotate_right" else ("⬅️" if action == "rotate_left" else "⏸️")
    lines.append(f"{arrow} Final decision: {action.replace('_',' ').upper()} → {final_angle}°")
 
    return "\n".join(lines)