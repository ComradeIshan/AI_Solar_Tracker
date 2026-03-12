# =============================================================================
# server_api.py — Real ESP32 Server Communication
# =============================================================================
# STATUS: Stub — functions raise NotImplementedError until server is live.
#         Replace demo_data_provider calls with these once server is ready.
# =============================================================================
 
import time
import requests
from typing import Optional
from config import ENDPOINTS, MAX_RETRIES, RETRY_DELAY_SECONDS, REQUEST_TIMEOUT_SECONDS
from logger import get_logger
 
log = get_logger("ServerAPI")
 
 
# ── Generic HTTP helper ───────────────────────────────────────────────────────
 
def _get(url: str, params: Optional[dict] = None) -> dict:
    """
    GET request with retry logic and structured error handling.
    Returns parsed JSON dict or raises on permanent failure.
    """
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            data = response.json()
            log.debug(f"GET {url} → {response.status_code}")
            return data
 
        except requests.exceptions.Timeout:
            last_error = f"Timeout on attempt {attempt}/{MAX_RETRIES}"
            log.warning(f"[ServerAPI] {last_error} for {url}")
 
        except requests.exceptions.ConnectionError:
            last_error = f"Connection refused on attempt {attempt}/{MAX_RETRIES}"
            log.warning(f"[ServerAPI] {last_error} — is the ESP32 server running?")
 
        except requests.exceptions.HTTPError as e:
            last_error = f"HTTP error: {e}"
            log.error(f"[ServerAPI] {last_error}")
            break  # HTTP errors (4xx/5xx) → don't retry
 
        except ValueError as e:
            last_error = f"JSON decode error: {e}"
            log.error(f"[ServerAPI] {last_error}")
            break
 
        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY_SECONDS)
 
    raise ConnectionError(f"[ServerAPI] All retries failed for {url}: {last_error}")
 
 
def _post(url: str, payload: dict) -> dict:
    """
    POST request with retry logic.  Returns server response dict.
    """
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.post(
                url,
                json=payload,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            log.debug(f"POST {url} → {response.status_code}")
            return response.json()
 
        except requests.exceptions.Timeout:
            last_error = f"Timeout on attempt {attempt}/{MAX_RETRIES}"
            log.warning(f"[ServerAPI] {last_error} for {url}")
 
        except requests.exceptions.ConnectionError:
            last_error = "Connection refused"
            log.warning(f"[ServerAPI] {last_error} — is the ESP32 server running?")
 
        except requests.exceptions.HTTPError as e:
            last_error = f"HTTP error: {e}"
            log.error(f"[ServerAPI] {last_error}")
            break
 
        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY_SECONDS)
 
    raise ConnectionError(f"[ServerAPI] All retries failed for {url}: {last_error}")
 
 
# ── Public API functions (called from main.py when DEMO_MODE = False) ─────────
 
def fetch_ldr_readings() -> dict:
    """
    Fetch 4-channel LDR readings from ESP32.
    Expected JSON: {top_left, top_right, bottom_left, bottom_right, timestamp}
    """
    return _get(ENDPOINTS["ldr_data"])
 
 
def fetch_power_data() -> dict:
    """
    Fetch voltage + current from INA219 sensor on ESP32.
    Expected JSON: {voltage_v, current_a, power_w, timestamp}
    """
    return _get(ENDPOINTS["power_data"])
 
 
def fetch_latest_image() -> dict:
    """
    Fetch latest JPEG snapshot URL from ESP32-CAM.
    Expected JSON: {image_url, timestamp}
    Downloads image to a temp file and returns local path + URL.
    """
    import tempfile, os
    meta = _get(ENDPOINTS["camera_image"])
    image_url = meta.get("image_url")
 
    if not image_url:
        raise ValueError("[ServerAPI] Server returned no image_url")
 
    # Download image bytes
    resp = requests.get(image_url, timeout=REQUEST_TIMEOUT_SECONDS)
    resp.raise_for_status()
 
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
    tmp.write(resp.content)
    tmp.close()
 
    meta["image_path"] = tmp.name
    meta["source"] = "LIVE"
    return meta
 
 
def send_rotation_command(angle: float) -> dict:
    """
    Send final rotation angle to ESP32 motor controller.
    Payload: {angle: float}
    """
    payload = {"angle": round(float(angle), 1)}
    return _post(ENDPOINTS["send_command"], payload)
 
 
def check_server_health() -> bool:
    """Ping server status endpoint. Returns True if reachable."""
    try:
        _get(ENDPOINTS["status"])
        return True
    except Exception:
        return False