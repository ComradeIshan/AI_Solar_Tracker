# =============================================================================
# main.py — AI Solar Tracker — System Loop Scheduler
# =============================================================================
# Entry point.  Runs a background polling thread every POLL_INTERVAL_SECONDS.
# All AI analysis happens in the background; results are written to a shared
# state dict that dashboard.py reads via Streamlit's session state.
# =============================================================================
 
import threading
import time
from datetime import datetime
from config import POLL_INTERVAL_SECONDS, DEMO_MODE
from logger import get_logger
from predictor import PowerPredictor
 
log = get_logger("Main")
 
# ── Shared state (thread-safe via lock) ───────────────────────────────────────
_state_lock   = threading.Lock()
_shared_state: dict = {
    "ldr":        {},
    "power":      {},
    "cam":        {},
    "image_ai":   {},
    "sensor_ai":  {},
    "prediction": {},
    "decision":   {},
    "command":    {},
    "last_update": None,
    "cycle_count":  0,
    "errors":      [],
}
 
 
def get_state() -> dict:
    """Thread-safe snapshot of current shared state for dashboard."""
    with _state_lock:
        import copy
        return copy.deepcopy(_shared_state)
 
 
def _update_state(**kwargs) -> None:
    with _state_lock:
        _shared_state.update(kwargs)
        _shared_state["last_update"] = datetime.utcnow().isoformat()
 
 
# ── Single polling cycle ──────────────────────────────────────────────────────
 
def run_cycle(predictor: PowerPredictor) -> None:
    """Execute one full sense → analyse → decide → command cycle."""
    cycle_num = _shared_state["cycle_count"] + 1
    log.info(f"{'─'*60}")
    log.info(f"[Main] ⚙️  Cycle #{cycle_num} starting…")
 
    # ── Step 1: Fetch data ────────────────────────────────────────────────────
    try:
        if DEMO_MODE:
            from demo_data_provider import get_all_demo_data
            data = get_all_demo_data()
        else:
            from server_api import fetch_ldr_readings, fetch_power_data, fetch_latest_image
            data = {
                "ldr":   fetch_ldr_readings(),
                "power": fetch_power_data(),
                "cam":   fetch_latest_image(),
            }
        _update_state(ldr=data["ldr"], power=data["power"], cam=data["cam"])
    except Exception as e:
        log.error(f"[Main] Data fetch failed: {e}")
        with _state_lock:
            _shared_state["errors"].append({"cycle": cycle_num, "stage": "fetch", "error": str(e)})
        return
 
    # ── Step 2: Vision AI (image analysis) ────────────────────────────────────
    try:
        from image_ai import analyze_image
        img_result = analyze_image(data["cam"].get("image_path", ""))
        _update_state(image_ai=img_result)
    except Exception as e:
        log.error(f"[Main] Image AI failed: {e}")
        img_result = {"sun_detected": False, "confidence": 0.0, "recommended_action": "hold_position"}
        _update_state(image_ai=img_result)
 
    # ── Step 3: Sensor AI (LDR analysis) ──────────────────────────────────────
    try:
        from sensor_ai import analyze_ldr
        sen_result = analyze_ldr(data["ldr"])
        _update_state(sensor_ai=sen_result)
    except Exception as e:
        log.error(f"[Main] Sensor AI failed: {e}")
        sen_result = {"suggested_angle": 0.0, "confidence": 0.0}
        _update_state(sensor_ai=sen_result)
 
    # ── Step 4: Power predictor ───────────────────────────────────────────────
    try:
        predictor.update(data["power"])
        pred_result = predictor.predict()
        _update_state(prediction=pred_result)
    except Exception as e:
        log.error(f"[Main] Predictor failed: {e}")
        pred_result = {"trend": "unknown", "buffer_size": 0, "message": str(e)}
        _update_state(prediction=pred_result)
 
    # ── Step 5: Decision engine ───────────────────────────────────────────────
    try:
        from decision_engine import fuse_decision
        current_angle = _shared_state.get("decision", {}).get("final_angle", 0.0)
        decision = fuse_decision(img_result, sen_result, pred_result, current_angle)
        _update_state(decision=decision)
    except Exception as e:
        log.error(f"[Main] Decision engine failed: {e}")
        decision = {"final_angle": 0.0, "action_label": "hold_position", "confidence": 0.0, "reasoning": str(e)}
        _update_state(decision=decision)
 
    # ── Step 6: Send command ──────────────────────────────────────────────────
    try:
        from command_sender import send_command
        cmd_result = send_command(decision)
        _update_state(command=cmd_result)
    except Exception as e:
        log.error(f"[Main] Command sender failed: {e}")
        _update_state(command={"success": False, "error": str(e)})
 
    # ── Bookkeeping ───────────────────────────────────────────────────────────
    with _state_lock:
        _shared_state["cycle_count"] = cycle_num
    log.info(f"[Main] ✅ Cycle #{cycle_num} complete — angle={decision.get('final_angle')}°")
 
 
# ── Background polling thread ─────────────────────────────────────────────────
 
def _polling_loop(stop_event: threading.Event) -> None:
    predictor = PowerPredictor()
    log.info(f"[Main] 🔄 Polling loop started (interval={POLL_INTERVAL_SECONDS}s, demo={DEMO_MODE})")
    while not stop_event.is_set():
        try:
            run_cycle(predictor)
        except Exception as e:
            log.critical(f"[Main] Unhandled cycle exception: {e}")
        stop_event.wait(POLL_INTERVAL_SECONDS)
    log.info("[Main] 🛑 Polling loop stopped.")
 
 
_stop_event   = threading.Event()
_poll_thread: threading.Thread | None = None
 
 
def start_background_loop() -> None:
    """Start the polling thread (idempotent — safe to call multiple times)."""
    global _poll_thread
    if _poll_thread and _poll_thread.is_alive():
        return
    _stop_event.clear()
    _poll_thread = threading.Thread(
        target=_polling_loop,
        args=(_stop_event,),
        daemon=True,
        name="SolarTrackerPoller",
    )
    _poll_thread.start()
    log.info("[Main] Background polling thread launched.")
 
 
def stop_background_loop() -> None:
    _stop_event.set()
    if _poll_thread:
        _poll_thread.join(timeout=10)
    log.info("[Main] Background polling thread stopped.")
 
 
# ── CLI entry-point (standalone, no dashboard) ───────────────────────────────
 
if __name__ == "__main__":
    log.info("=" * 60)
    log.info("  ☀️  AI Solar Tracker — Starting (CLI mode)")
    log.info(f"  DEMO_MODE = {DEMO_MODE}")
    log.info("=" * 60)
 
    predictor = PowerPredictor()
    try:
        while True:
            run_cycle(predictor)
            time.sleep(POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        log.info("\n[Main] KeyboardInterrupt — shutting down.")