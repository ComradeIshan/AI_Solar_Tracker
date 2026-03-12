# =============================================================================
# config.py — Global Configuration for AI Solar Tracker
# =============================================================================
 
import os
 
# ── Server ────────────────────────────────────────────────────────────────────
SERVER_HOST = "http://localhost"
SERVER_PORT = 5000
SERVER_BASE_URL = f"{SERVER_HOST}:{SERVER_PORT}"
 
ENDPOINTS = {
    "ldr_data":       f"{SERVER_BASE_URL}/api/ldr",
    "power_data":     f"{SERVER_BASE_URL}/api/power",
    "camera_image":   f"{SERVER_BASE_URL}/api/image",
    "send_command":   f"{SERVER_BASE_URL}/api/command",
    "status":         f"{SERVER_BASE_URL}/api/status",
}
 
# ── Polling ───────────────────────────────────────────────────────────────────
POLL_INTERVAL_SECONDS = 2
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 1
REQUEST_TIMEOUT_SECONDS = 5
 
# ── AI / Vision ───────────────────────────────────────────────────────────────
# Set via environment variable:  export ANTHROPIC_API_KEY="sk-ant-..."
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = "claude-sonnet-4-20250514"
 
# ── Solar Tracker Hardware ────────────────────────────────────────────────────
NUM_LDR_SENSORS = 4          # top-left, top-right, bottom-left, bottom-right
ANGLE_MIN = -90              # degrees, full left
ANGLE_MAX = 90               # degrees, full right
ANGLE_STEP = 5               # smallest rotation step
IMBALANCE_THRESHOLD = 50     # LDR ADC difference to trigger movement
 
# ── Predictor ─────────────────────────────────────────────────────────────────
POWER_HISTORY_BUFFER = 60    # keep last N readings for regression
PREDICTION_HORIZON = 10      # predict N steps ahead
 
# ── Dashboard ────────────────────────────────────────────────────────────────
DASHBOARD_TITLE = "☀️ AI Solar Tracker — Live Command Center"
DASHBOARD_REFRESH_MS = 2000
 
# ── Logging ──────────────────────────────────────────────────────────────────
LOG_FILE = "solar_tracker.log"
LOG_LEVEL = "DEBUG"
 
# ── Demo / Paths ──────────────────────────────────────────────────────────────
DEMO_IMAGE_PATH = "assets/demo_sky.jpg"   # placeholder image for demo mode
DEMO_MODE = True                          # flip to False when server is live
 