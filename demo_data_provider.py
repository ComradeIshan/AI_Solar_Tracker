# =============================================================================
# demo_data_provider.py — Temporary Fake Data Generator
# =============================================================================
# PURPOSE: Simulates ESP32 + ESP32-CAM sensor output while the real server
#          is not yet available.
#
# REPLACEMENT GUIDE:
#   When the server is ready, delete this entire file and update main.py to
#   import from server_api.py instead.  See DEMO DATA BLOCK comment below.
# =============================================================================
 
import random
import time
from datetime import datetime
from pathlib import Path
from config import NUM_LDR_SENSORS, DEMO_IMAGE_PATH
from logger import get_logger
 
log = get_logger("DemoData")
 
######################### DEMO DATA BLOCK (REPLACE LATER) #########################
#
#  Everything inside this block is FAKE / SIMULATED data.
#  When the ESP32 server is live, replace calls to these functions with
#  equivalent calls in server_api.py:
#
#    get_ldr_readings()   →  server_api.fetch_ldr_readings()
#    get_power_reading()  →  server_api.fetch_power_data()
#    get_camera_image()   →  server_api.fetch_latest_image()
#
####################################################################################
 
 
def get_ldr_readings() -> dict:
    """
    DEMO: Simulate 4 LDR sensor readings (ADC 0-4095).
    Positions: top_left, top_right, bottom_left, bottom_right.
 
    REPLACE WITH: server_api.fetch_ldr_readings()
    """
    base = random.randint(1500, 3500)
    noise = lambda: random.randint(-400, 400)
 
    readings = {
        "top_left":     max(0, min(4095, base + noise())),
        "top_right":    max(0, min(4095, base + noise())),
        "bottom_left":  max(0, min(4095, base + noise())),
        "bottom_right": max(0, min(4095, base + noise())),
        "timestamp":    datetime.utcnow().isoformat(),
        "source":       "DEMO",
    }
    log.debug(f"[DEMO LDR] {readings}")
    return readings
 
 
def get_power_reading() -> dict:
    """
    DEMO: Simulate voltage + current from INA219 or ADC.
 
    REPLACE WITH: server_api.fetch_power_data()
    """
    voltage = round(random.uniform(11.5, 18.5), 2)   # Volts
    current = round(random.uniform(0.1, 3.5), 3)     # Amps
    power   = round(voltage * current, 3)             # Watts
 
    reading = {
        "voltage_v":   voltage,
        "current_a":   current,
        "power_w":     power,
        "timestamp":   datetime.utcnow().isoformat(),
        "source":      "DEMO",
    }
    log.debug(f"[DEMO POWER] {reading}")
    return reading
 
 
def get_camera_image() -> dict:
    """
    DEMO: Return a local sample image path instead of a live JPEG from ESP32-CAM.
    Creates a placeholder PNG if the demo asset doesn't exist.
 
    REPLACE WITH: server_api.fetch_latest_image()
    """
    image_path = Path(DEMO_IMAGE_PATH)
 
    # ── Auto-generate a placeholder if the demo image is missing ─────────────
    if not image_path.exists():
        image_path.parent.mkdir(parents=True, exist_ok=True)
        _create_placeholder_image(image_path)
 
    result = {
        "image_path": str(image_path),
        "image_url":  None,                         # real server will fill this
        "timestamp":  datetime.utcnow().isoformat(),
        "source":     "DEMO",
    }
    log.debug(f"[DEMO CAM] {result}")
    return result
 
 
# ── Helper: create a simple placeholder sky image ─────────────────────────────
 
def _create_placeholder_image(path: Path) -> None:
    """Generate a minimal sky-gradient PNG so the UI always has something to show."""
    try:
        from PIL import Image, ImageDraw
        width, height = 640, 480
        img = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(img)
 
        # Sky gradient (top blue → horizon light)
        for y in range(height):
            r = int(135 + (y / height) * 80)
            g = int(206 + (y / height) * 30)
            b = 235
            draw.line([(0, y), (width, y)], fill=(r, g, b))
 
        # Fake sun circle
        sun_x = random.randint(200, 440)
        sun_y = random.randint(80, 220)
        draw.ellipse(
            [sun_x - 40, sun_y - 40, sun_x + 40, sun_y + 40],
            fill=(255, 240, 50),
        )
 
        img.save(str(path))
        log.info(f"[DEMO CAM] Placeholder image created at {path}")
    except ImportError:
        # PIL not installed – create an empty file so Path.exists() stays True
        path.write_bytes(b"")
        log.warning("[DEMO CAM] Pillow not installed; using empty placeholder.")
 
 
####################################################################################
#                         END OF DEMO DATA BLOCK
####################################################################################
 
 
def get_all_demo_data() -> dict:
    """
    Convenience wrapper: fetch all simulated sensor data in one call.
    main.py calls this during demo mode.
    """
    return {
        "ldr":   get_ldr_readings(),
        "power": get_power_reading(),
        "cam":   get_camera_image(),
    }