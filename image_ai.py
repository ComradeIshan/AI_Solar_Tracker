# =============================================================================
# image_ai.py — Vision AI: Sun Position + Cloud Cover Analysis
# =============================================================================
# Uses Anthropic Claude Vision API to analyze sky images from ESP32-CAM.
# Falls back to a heuristic result if the API key is not configured.
# =============================================================================
 
import base64
import json
import re
from pathlib import Path
from typing import Optional
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL
from logger import get_logger
 
log = get_logger("ImageAI")
 
# ── Prompt sent to Claude Vision ──────────────────────────────────────────────
VISION_PROMPT = """You are an AI assistant for a solar panel tracking system.
Analyze this sky image captured by a solar tracker camera and respond ONLY with
a valid JSON object (no markdown, no explanation) using exactly this schema:
 
{
  "sun_detected": true | false,
  "sun_position": {
    "horizontal": "left" | "center" | "right" | "unknown",
    "vertical":   "high" | "mid" | "low" | "unknown",
    "angle_hint": <estimated degrees from center, negative=left, 0=center, +right, null if unknown>
  },
  "cloud_cover": "clear" | "partial" | "overcast" | "unknown",
  "cloud_blocking_sun": true | false,
  "brightness_estimate": <0.0 to 1.0>,
  "recommended_action": "track_sun" | "hold_position" | "return_to_center",
  "confidence": <0.0 to 1.0>,
  "notes": "<one sentence>"
}"""
 
 
def analyze_image(image_path: str) -> dict:
    """
    Send sky image to Claude Vision API and parse the structured response.
 
    Args:
        image_path: Local file path to the captured sky image.
 
    Returns:
        dict with sun position, cloud cover, recommended action, confidence.
    """
    path = Path(image_path)
 
    if not path.exists() or path.stat().st_size == 0:
        log.warning(f"[ImageAI] Image not found or empty: {image_path}")
        return _fallback_result("Image file missing or empty")
 
    if not ANTHROPIC_API_KEY:
        log.warning("[ImageAI] ANTHROPIC_API_KEY not set — using heuristic fallback")
        return _heuristic_analysis(path)
 
    try:
        return _call_claude_vision(path)
    except Exception as e:
        log.error(f"[ImageAI] Claude API call failed: {e}")
        return _fallback_result(str(e))
 
 
# ── Claude Vision API call ────────────────────────────────────────────────────
 
def _call_claude_vision(image_path: Path) -> dict:
    """Encode image as base64, call Claude, parse JSON response."""
    import anthropic
 
    # Determine media type
    suffix = image_path.suffix.lower()
    media_type_map = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png",  ".gif": "image/gif",
        ".webp": "image/webp",
    }
    media_type = media_type_map.get(suffix, "image/jpeg")
 
    # Encode image
    with open(image_path, "rb") as f:
        image_b64 = base64.standard_b64encode(f.read()).decode("utf-8")
 
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
 
    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=512,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": image_b64,
                        },
                    },
                    {"type": "text", "text": VISION_PROMPT},
                ],
            }
        ],
    )
 
    raw_text = message.content[0].text.strip()
    log.debug(f"[ImageAI] Claude raw response: {raw_text[:200]}")
 
    # Strip any accidental markdown fences
    raw_text = re.sub(r"```(?:json)?", "", raw_text).strip().rstrip("`")
    result = json.loads(raw_text)
    result["source"] = "claude_vision"
    log.info(
        f"[ImageAI] sun={result.get('sun_detected')} | "
        f"cloud={result.get('cloud_cover')} | "
        f"action={result.get('recommended_action')} | "
        f"conf={result.get('confidence')}"
    )
    return result
 
 
# ── Heuristic fallback (no API key) ──────────────────────────────────────────
 
def _heuristic_analysis(image_path: Path) -> dict:
    """
    Basic pixel-brightness heuristic when Claude API is unavailable.
    Estimates sun position from the brightest image region.
    """
    try:
        from PIL import Image
        import numpy as np
 
        img = Image.open(image_path).convert("L").resize((64, 48))
        arr = np.array(img, dtype=float)
        brightness = float(arr.mean() / 255.0)
 
        # Find brightest column (rough horizontal sun position)
        col_means = arr.mean(axis=0)
        bright_col = int(col_means.argmax())
        center = 32
        angle_hint = round((bright_col - center) / center * 90, 1)
        horizontal = "left" if angle_hint < -10 else ("right" if angle_hint > 10 else "center")
 
        row_means = arr.mean(axis=1)
        bright_row = int(row_means.argmax())
        vertical = "high" if bright_row < 16 else ("low" if bright_row > 32 else "mid")
 
        cloud_cover = "clear" if brightness > 0.6 else ("partial" if brightness > 0.3 else "overcast")
 
        result = {
            "sun_detected":       brightness > 0.35,
            "sun_position":       {"horizontal": horizontal, "vertical": vertical, "angle_hint": angle_hint},
            "cloud_cover":        cloud_cover,
            "cloud_blocking_sun": brightness < 0.3,
            "brightness_estimate": round(brightness, 3),
            "recommended_action": "track_sun" if brightness > 0.4 else "hold_position",
            "confidence":         0.45,
            "notes":              "Heuristic fallback — Claude API key not configured.",
            "source":             "heuristic",
        }
        log.info(f"[ImageAI] Heuristic: brightness={brightness:.2f} angle_hint={angle_hint}°")
        return result
 
    except Exception as e:
        log.error(f"[ImageAI] Heuristic failed: {e}")
        return _fallback_result(str(e))
 
 
def _fallback_result(reason: str) -> dict:
    """Safe default returned when analysis cannot be performed."""
    return {
        "sun_detected":        False,
        "sun_position":        {"horizontal": "unknown", "vertical": "unknown", "angle_hint": None},
        "cloud_cover":         "unknown",
        "cloud_blocking_sun":  False,
        "brightness_estimate": 0.0,
        "recommended_action":  "hold_position",
        "confidence":          0.0,
        "notes":               f"Analysis unavailable: {reason}",
        "source":              "fallback",
    }