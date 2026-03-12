# =============================================================================
# dashboard.py — Streamlit Live Dashboard
# =============================================================================
# Run with:  streamlit run dashboard.py
# The dashboard auto-refreshes every DASHBOARD_REFRESH_MS milliseconds.
# =============================================================================
 
import streamlit as st
from datetime import datetime
from config import DASHBOARD_TITLE, DASHBOARD_REFRESH_MS, DEMO_MODE
 
# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="AI Solar Tracker",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="collapsed",
)
 
# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Inter:wght@300;400;600&display=swap');
 
  html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: #0d1117;
    color: #e6edf3;
  }
  .main { background-color: #0d1117; }
 
  /* Title */
  .tracker-title {
    font-family: 'Space Mono', monospace;
    font-size: 1.8rem;
    font-weight: 700;
    color: #f0a500;
    text-shadow: 0 0 20px rgba(240,165,0,0.4);
    margin-bottom: 0;
  }
  .tracker-sub {
    font-size: 0.85rem;
    color: #8b949e;
    font-family: 'Space Mono', monospace;
    margin-top: 2px;
  }
 
  /* Metric cards */
  .metric-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 16px 20px;
    margin-bottom: 12px;
  }
  .metric-label {
    font-size: 0.75rem;
    color: #8b949e;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    font-family: 'Space Mono', monospace;
  }
  .metric-value {
    font-size: 1.6rem;
    font-weight: 700;
    font-family: 'Space Mono', monospace;
    color: #58a6ff;
  }
  .metric-unit {
    font-size: 0.9rem;
    color: #8b949e;
    margin-left: 4px;
  }
 
  /* Status badge */
  .badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-family: 'Space Mono', monospace;
    font-weight: 700;
    letter-spacing: 0.05em;
  }
  .badge-green  { background: #1a3a2a; color: #3fb950; border: 1px solid #3fb950; }
  .badge-yellow { background: #2d2208; color: #d29922; border: 1px solid #d29922; }
  .badge-red    { background: #2d0f0f; color: #f85149; border: 1px solid #f85149; }
  .badge-blue   { background: #0d1f33; color: #58a6ff; border: 1px solid #58a6ff; }
  .badge-demo   { background: #1a0d33; color: #bc8cff; border: 1px solid #bc8cff; }
 
  /* Reasoning box */
  .reasoning-box {
    background: #161b22;
    border-left: 3px solid #f0a500;
    border-radius: 0 8px 8px 0;
    padding: 14px 18px;
    font-family: 'Space Mono', monospace;
    font-size: 0.78rem;
    line-height: 1.8;
    color: #c9d1d9;
    white-space: pre-wrap;
  }
 
  /* LDR grid */
  .ldr-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    grid-template-rows: 1fr 1fr;
    gap: 6px;
    max-width: 200px;
    margin: 8px auto;
  }
  .ldr-cell {
    background: #21262d;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 10px;
    text-align: center;
    font-family: 'Space Mono', monospace;
    font-size: 0.8rem;
  }
  .ldr-cell-label { font-size: 0.65rem; color: #8b949e; }
 
  /* Section header */
  .section-header {
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    color: #8b949e;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    border-bottom: 1px solid #21262d;
    padding-bottom: 6px;
    margin-bottom: 12px;
  }
 
  /* Angle gauge */
  .angle-display {
    text-align: center;
    padding: 20px;
    background: #161b22;
    border-radius: 12px;
    border: 1px solid #30363d;
  }
  .angle-number {
    font-family: 'Space Mono', monospace;
    font-size: 3rem;
    font-weight: 700;
    color: #f0a500;
  }
 
  /* Divider */
  hr { border-color: #21262d; }
 
  /* Hide streamlit chrome */
  #MainMenu, footer, header { visibility: hidden; }
  .block-container { padding-top: 1rem; padding-bottom: 0; }
</style>
""", unsafe_allow_html=True)
 
 
# ── Auto-refresh ──────────────────────────────────────────────────────────────
try:
    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=DASHBOARD_REFRESH_MS, key="solar_refresh")
except ImportError:
    pass  # autorefresh is optional
 
 
# ── Start background loop (idempotent) ────────────────────────────────────────
import main as tracker_main
if "loop_started" not in st.session_state:
    tracker_main.start_background_loop()
    st.session_state["loop_started"] = True
 
 
# ── Fetch latest state ────────────────────────────────────────────────────────
state = tracker_main.get_state()
ldr        = state.get("ldr", {})
power      = state.get("power", {})
cam        = state.get("cam", {})
img_ai     = state.get("image_ai", {})
sen_ai     = state.get("sensor_ai", {})
prediction = state.get("prediction", {})
decision   = state.get("decision", {})
command    = state.get("command", {})
cycle      = state.get("cycle_count", 0)
last_upd   = state.get("last_update", "–")
 
 
# ═══════════════════════════════════════════════════════════════════════════════
# HEADER ROW
# ═══════════════════════════════════════════════════════════════════════════════
col_title, col_status = st.columns([3, 1])
 
with col_title:
    st.markdown(f'<div class="tracker-title">☀️ AI Solar Tracker</div>', unsafe_allow_html=True)
    mode_badge = '<span class="badge badge-demo">● DEMO MODE</span>' if DEMO_MODE else '<span class="badge badge-green">● LIVE</span>'
    st.markdown(
        f'<div class="tracker-sub">Command Center &nbsp;|&nbsp; Cycle #{cycle} &nbsp;|&nbsp; {last_upd} &nbsp;|&nbsp; {mode_badge}</div>',
        unsafe_allow_html=True,
    )
 
with col_status:
    cmd_ok = command.get("success", False)
    cmd_badge = '<span class="badge badge-green">CMD ✓ SENT</span>' if cmd_ok else '<span class="badge badge-yellow">CMD ⏳</span>'
    st.markdown(f"<div style='text-align:right; padding-top:14px'>{cmd_badge}</div>", unsafe_allow_html=True)
 
st.markdown("<hr>", unsafe_allow_html=True)
 
 
# ═══════════════════════════════════════════════════════════════════════════════
# MAIN GRID  [Camera | Angle + Reasoning | LDR Grid]
# ═══════════════════════════════════════════════════════════════════════════════
col_cam, col_decision, col_ldr = st.columns([2, 3, 2])
 
# ── Camera feed ───────────────────────────────────────────────────────────────
with col_cam:
    st.markdown('<div class="section-header">📷 Camera Feed</div>', unsafe_allow_html=True)
    image_path = cam.get("image_path")
    if image_path:
        try:
            from pathlib import Path
            if Path(image_path).exists() and Path(image_path).stat().st_size > 0:
                st.image(image_path, use_container_width=True)
            else:
                st.info("Awaiting camera frame…")
        except Exception:
            st.info("Image unavailable")
    else:
        st.info("No image path received yet.")
 
    # Cloud + sun status
    sun_badge  = '<span class="badge badge-yellow">☀️ SUN DETECTED</span>' if img_ai.get("sun_detected") else '<span class="badge badge-blue">🌑 NO SUN</span>'
    cloud_raw  = img_ai.get("cloud_cover", "unknown")
    cloud_map  = {"clear": "badge-green", "partial": "badge-yellow", "overcast": "badge-red", "unknown": "badge-blue"}
    cloud_badge = f'<span class="badge {cloud_map.get(cloud_raw,"badge-blue")}">☁️ {cloud_raw.upper()}</span>'
    st.markdown(f"<div style='margin-top:8px'>{sun_badge} &nbsp; {cloud_badge}</div>", unsafe_allow_html=True)
 
    if img_ai.get("cloud_blocking_sun"):
        st.warning("⚠️ Cloud blocking sun — reduced tracking confidence")
 
 
# ── Decision / Angle / Reasoning ─────────────────────────────────────────────
with col_decision:
    st.markdown('<div class="section-header">🧠 AI Decision</div>', unsafe_allow_html=True)
 
    final_angle = decision.get("final_angle", 0.0)
    action      = decision.get("action_label", "–")
    confidence  = decision.get("confidence", 0.0)
    reasoning   = decision.get("reasoning", "Waiting for first cycle…")
 
    action_icon = {"rotate_right": "➡️", "rotate_left": "⬅️", "hold_position": "⏸️"}.get(action, "🔄")
    conf_cls    = "badge-green" if confidence > 0.6 else ("badge-yellow" if confidence > 0.3 else "badge-red")
 
    # Angle gauge
    st.markdown(f"""
    <div class="angle-display">
        <div class="metric-label">Final Rotation Angle</div>
        <div class="angle-number">{final_angle:+.1f}°</div>
        <div style="margin-top:8px">
            {action_icon} <span class="badge badge-blue">{action.replace('_',' ').upper()}</span>
            &nbsp;
            <span class="badge {conf_cls}">CONF {confidence:.0%}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
 
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">🔍 Reasoning</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="reasoning-box">{reasoning}</div>', unsafe_allow_html=True)
 
    # Vote breakdown
    votes = decision.get("votes", {})
    if votes:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="section-header">🗳 Vote Breakdown</div>', unsafe_allow_html=True)
        vc1, vc2, vc3 = st.columns(3)
        with vc1:
            st.metric("Vision", f"{votes.get('vision_angle', 0):+.1f}°")
        with vc2:
            st.metric("Sensor", f"{votes.get('sensor_angle', 0):+.1f}°")
        with vc3:
            st.metric("Predictor", f"{votes.get('predict_nudge', 0):+.1f}°")
 
 
# ── LDR Sensor Grid ───────────────────────────────────────────────────────────
with col_ldr:
    st.markdown('<div class="section-header">📡 LDR Sensors</div>', unsafe_allow_html=True)
    ldr_vals = sen_ai.get("ldr_values", {})
    tl = ldr_vals.get("tl", ldr.get("top_left", 0))
    tr = ldr_vals.get("tr", ldr.get("top_right", 0))
    bl = ldr_vals.get("bl", ldr.get("bottom_left", 0))
    br = ldr_vals.get("br", ldr.get("bottom_right", 0))
 
    def ldr_color(v):
        if v > 2700: return "#3fb950"
        if v > 1500: return "#d29922"
        return "#8b949e"
 
    st.markdown(f"""
    <div class="ldr-grid">
        <div class="ldr-cell">
            <div class="ldr-cell-label">TOP LEFT</div>
            <div style="color:{ldr_color(tl)};font-weight:700">{int(tl)}</div>
        </div>
        <div class="ldr-cell">
            <div class="ldr-cell-label">TOP RIGHT</div>
            <div style="color:{ldr_color(tr)};font-weight:700">{int(tr)}</div>
        </div>
        <div class="ldr-cell">
            <div class="ldr-cell-label">BOT LEFT</div>
            <div style="color:{ldr_color(bl)};font-weight:700">{int(bl)}</div>
        </div>
        <div class="ldr-cell">
            <div class="ldr-cell-label">BOT RIGHT</div>
            <div style="color:{ldr_color(br)};font-weight:700">{int(br)}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
 
    h_imbal = sen_ai.get("horizontal_imbal", 0)
    st.markdown(f"""
    <div style="text-align:center; margin-top:12px">
        <div class="metric-label">Horizontal Imbalance</div>
        <div style="font-family:'Space Mono',monospace;font-size:1.3rem;color:{'#3fb950' if abs(h_imbal)<100 else '#d29922'}">{h_imbal:+.0f}</div>
    </div>
    """, unsafe_allow_html=True)
 
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">⚡ Power</div>', unsafe_allow_html=True)
    pw = power.get("power_w", 0)
    vt = power.get("voltage_v", 0)
    am = power.get("current_a", 0)
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Power</div>
        <div class="metric-value">{pw:.2f}<span class="metric-unit">W</span></div>
    </div>
    <div style="display:flex; gap:8px">
        <div class="metric-card" style="flex:1">
            <div class="metric-label">Voltage</div>
            <div style="font-family:'Space Mono',monospace;font-size:1.1rem;color:#58a6ff">{vt:.1f}V</div>
        </div>
        <div class="metric-card" style="flex:1">
            <div class="metric-label">Current</div>
            <div style="font-family:'Space Mono',monospace;font-size:1.1rem;color:#58a6ff">{am:.2f}A</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
 
 
# ═══════════════════════════════════════════════════════════════════════════════
# POWER PREDICTION CHART
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("<hr>", unsafe_allow_html=True)
chart_col, stats_col = st.columns([3, 1])
 
with chart_col:
    st.markdown('<div class="section-header">📈 Power Prediction Chart</div>', unsafe_allow_html=True)
    pred_message = prediction.get("message", "Collecting data…")
    if prediction.get("buffer_size", 0) >= 3:
        from predictor import PowerPredictor
        _tmp_predictor_for_plot = PowerPredictor()
        _tmp_predictor_for_plot._history.extend(prediction.get("history", []))
        fig = _tmp_predictor_for_plot.build_figure(prediction)
        if fig:
            st.pyplot(fig, use_container_width=True)
        else:
            st.info(pred_message)
    else:
        st.info(pred_message)
 
with stats_col:
    st.markdown('<div class="section-header">📊 Stats</div>', unsafe_allow_html=True)
    trend = prediction.get("trend", "–")
    trend_icon = {"rising": "📈", "falling": "📉", "stable": "➡️"}.get(trend, "❓")
    st.metric("Trend", f"{trend_icon} {trend.title()}")
    st.metric("Avg Power", f"{prediction.get('avg_power_w', 0):.2f} W")
    st.metric("Peak Power", f"{prediction.get('peak_power_w', 0):.2f} W")
    st.metric("Efficiency", f"{prediction.get('efficiency_pct', 0):.1f} %")
    st.metric("Predicted Next", f"{prediction.get('predicted_next_w', 0):.2f} W")
    st.metric("Buffer", f"{prediction.get('buffer_size', 0)} samples")
 
 
# ═══════════════════════════════════════════════════════════════════════════════
# FOOTER
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("<hr>", unsafe_allow_html=True)
err_count = len(state.get("errors", []))
st.markdown(
    f'<div style="font-family:Space Mono,monospace;font-size:0.7rem;color:#484f58;text-align:center">'
    f'AI Solar Tracker &nbsp;·&nbsp; Cycles: {cycle} &nbsp;·&nbsp; Errors: {err_count} &nbsp;·&nbsp; '
    f'Refresh: {DASHBOARD_REFRESH_MS}ms &nbsp;·&nbsp; Built with ☀️ + 🤖'
    f'</div>',
    unsafe_allow_html=True,
)