# =============================================================================
# command_sender.py — Send Rotation Command to ESP32 Server
# =============================================================================
# Wraps the final angle decision in a structured JSON payload and POSTs it
# to the server.  Falls back to a local log-only mode during demo/offline.
# =============================================================================
 
from datetime import datetime
from config import DEMO_MODE
from logger import get_logger
 
log = get_logger("CommandSender")
 
 
def send_command(decision: dict) -> dict:
    """
    Build and dispatch a rotation command based on the decision engine output.
 
    Args:
        decision: Output of decision_engine.fuse_decision()
 
    Returns:
        Response dict: {success, angle_sent, server_response, timestamp}
    """
    angle      = decision.get("final_angle", 0.0)
    action     = decision.get("action_label", "hold_position")
    confidence = decision.get("confidence", 0.0)
 
    payload = _build_payload(angle, action, confidence)
    log.debug(f"[CmdSender] Payload: {payload}")
 
    if DEMO_MODE:
        return _demo_send(payload)
 
    return _live_send(payload)
 
 
# ── Payload builder ───────────────────────────────────────────────────────────
 
def _build_payload(angle: float, action: str, confidence: float) -> dict:
    return {
        "command":    "set_angle",
        "angle":      round(float(angle), 1),
        "action":     action,
        "confidence": round(float(confidence), 3),
        "timestamp":  datetime.utcnow().isoformat(),
        "source":     "ai_solar_tracker",
    }
 
 
# ── Demo mode: log only ───────────────────────────────────────────────────────
 
def _demo_send(payload: dict) -> dict:
    log.info(
        f"[CmdSender][DEMO] 🚀 Would send → angle={payload['angle']}° | "
        f"action={payload['action']} | conf={payload['confidence']:.2f}"
    )
    return {
        "success":         True,
        "angle_sent":      payload["angle"],
        "server_response": {"status": "demo_mode", "message": "Command logged (no server)"},
        "timestamp":       payload["timestamp"],
    }
 
 
# ── Live mode: POST to server ─────────────────────────────────────────────────
 
def _live_send(payload: dict) -> dict:
    try:
        from server_api import send_rotation_command
        response = send_rotation_command(payload["angle"])
        log.info(
            f"[CmdSender][LIVE] ✅ Sent angle={payload['angle']}° → "
            f"server_response={response}"
        )
        return {
            "success":         True,
            "angle_sent":      payload["angle"],
            "server_response": response,
            "timestamp":       payload["timestamp"],
        }
    except Exception as e:
        log.error(f"[CmdSender][LIVE] ❌ Failed to send command: {e}")
        return {
            "success":         False,
            "angle_sent":      payload["angle"],
            "server_response": {"error": str(e)},
            "timestamp":       payload["timestamp"],
        }