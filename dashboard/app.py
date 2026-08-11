"""
Logistics AI Agent — Control Tower dashboard.
Design direction: a dispatch control-room aesthetic (dark, monospace data,
teal = live/AI activity, amber/red = risk) rather than a generic form UI.
Default view is the live autonomous feed; manual tools are secondary.
"""

import os
import time
import requests
import streamlit as st
import pandas as pd
import pydeck as pdk
from streamlit_autorefresh import st_autorefresh

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="Logistics AI — Control Tower", layout="wide", page_icon="🛰️")

# ---------------- Design tokens & styling ----------------
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {
    --bg:#0B1220; --panel:#111827; --panel-2:#0F172A; --border:#1E293B;
    --teal:#14B8A6; --amber:#F59E0B; --red:#EF4444; --blue:#3B82F6;
    --text:#E2E8F0; --muted:#94A3B8;
}
html, body, [class*="css"] { font-family:'Inter', sans-serif; }
.block-container { padding-top:1.5rem; padding-bottom:2rem; max-width:1400px; }
.ct-header {
    display:flex; justify-content:space-between; align-items:center;
    padding:18px 24px; background:linear-gradient(135deg, #0F172A, #111827);
    border:1px solid var(--border); border-radius:14px; margin-bottom:18px;
}
.ct-brand { font-family:'Space Grotesk', sans-serif; font-weight:700; font-size:1.5rem; color:var(--text); letter-spacing:-0.01em; }
.ct-brand span { color:var(--teal); }
.ct-sub { font-family:'JetBrains Mono', monospace; font-size:0.72rem; color:var(--muted); margin-top:2px; }
.live-pill {
    display:flex; align-items:center; gap:8px; background:#0B1220;
    border:1px solid var(--teal); border-radius:999px; padding:6px 14px;
    font-family:'JetBrains Mono', monospace; font-size:0.75rem; color:var(--teal); font-weight:500;
}
.live-dot { width:8px; height:8px; border-radius:50%; background:var(--teal); animation:pulse 1.6s infinite; }
@keyframes pulse { 0%{opacity:1;} 50%{opacity:0.25;} 100%{opacity:1;} }
.kpi-row { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-bottom:18px; }
.kpi-card { background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:16px 18px; }
.kpi-label { font-family:'JetBrains Mono', monospace; font-size:0.68rem; color:var(--muted); text-transform:uppercase; letter-spacing:0.06em; }
.kpi-value { font-family:'Space Grotesk', sans-serif; font-size:1.9rem; font-weight:700; color:var(--text); margin-top:4px; }
.kpi-value.teal { color:var(--teal); } .kpi-value.amber { color:var(--amber); } .kpi-value.red { color:var(--red); }
.panel-title { font-family:'Space Grotesk', sans-serif; font-weight:700; font-size:1.02rem; color:var(--text); margin-bottom:10px; display:flex; align-items:center; gap:8px; }
.feed-card { background:var(--panel); border:1px solid var(--border); border-left:3px solid var(--blue); border-radius:8px; padding:11px 14px; margin-bottom:7px; }
.feed-card.order_assigned { border-left-color:var(--blue); }
.feed-card.delay_predicted { border-left-color:#A78BFA; }
.feed-card.fleet_alert { border-left-color:var(--red); background:#1A1013; }
.feed-card.coordinator_decision { border-left-color:var(--teal); background:#0D1A18; }
.feed-card.order_delivered { border-left-color:#22C55E; background:#0D1A13; }
.feed-card.email_sent { border-left-color:#38BDF8; background:#0B1826; }
.feed-time { font-family:'JetBrains Mono', monospace; font-size:0.68rem; color:var(--muted); }
.feed-summary { font-size:0.86rem; color:var(--text); margin-top:2px; font-weight:500; }
.fleet-card { background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:14px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center; }
.fleet-id { font-family:'JetBrains Mono', monospace; font-weight:500; color:var(--text); font-size:0.9rem; }
.status-dot { width:10px; height:10px; border-radius:50%; display:inline-block; margin-right:8px; }
.dot-healthy { background:var(--teal); } .dot-warning { background:var(--amber); } .dot-critical { background:var(--red); animation:pulse 1s infinite; }
.status-text { font-family:'JetBrains Mono', monospace; font-size:0.72rem; font-weight:500; text-transform:uppercase; }
.status-text.healthy { color:var(--teal); } .status-text.warning { color:var(--amber); } .status-text.critical { color:var(--red); }
.badge { display:inline-block; padding:3px 11px; border-radius:999px; font-family:'JetBrains Mono', monospace; font-size:0.7rem; font-weight:600; letter-spacing:0.03em; }
.badge-low { background:#0D1A18; color:var(--teal); border:1px solid var(--teal); }
.badge-medium { background:#1A160D; color:var(--amber); border:1px solid var(--amber); }
.badge-high { background:#1A1013; color:var(--red); border:1px solid var(--red); }
div[data-testid="stTabs"] button { font-family:'Inter', sans-serif; font-weight:500; }
</style>
""", unsafe_allow_html=True)

# ---------------- Header ----------------
st.markdown(f"""
<div class="ct-header">
    <div>
        <div class="ct-brand">LINE<span>·</span>OPS Control Tower</div>
        <div class="ct-sub">AUTONOMOUS LOGISTICS AGENT NETWORK — BACKEND {BACKEND_URL}</div>
    </div>
    <div class="live-pill"><span class="live-dot"></span>SYSTEM LIVE</div>
</div>
""", unsafe_allow_html=True)

live_tab, manual_tab = st.tabs(["🛰️ Live Feed", "🛠️ Manual Tools"])

# =========================================================
# LIVE TAB
# =========================================================
with live_tab:
    st_autorefresh(interval=5000, key="live_refresh")

    try:
        events = requests.get(f"{BACKEND_URL}/events", params={"limit": 30}, timeout=8).json()
    except Exception as e:
        events = []
        st.error(f"Can't reach backend at {BACKEND_URL}: {e}")

    try:
        fleet = requests.get(f"{BACKEND_URL}/fleet/status", timeout=8).json()
    except Exception:
        fleet = {}

    # ---- KPI strip ----
    orders_count = sum(1 for e in events if e["type"] == "order_assigned")
    high_risk_count = sum(1 for e in events if e["type"] == "delay_predicted" and e["details"].get("risk_level") == "high")
    healthy_trucks = sum(1 for v in fleet.values() if v["assessment"]["status"] == "healthy")
    ai_decisions = sum(1 for e in events if e["type"] == "coordinator_decision")

    st.markdown(f"""
    <div class="kpi-row">
        <div class="kpi-card"><div class="kpi-label">Orders Processed</div><div class="kpi-value">{orders_count}</div></div>
        <div class="kpi-card"><div class="kpi-label">High Delay Risk</div><div class="kpi-value amber">{high_risk_count}</div></div>
        <div class="kpi-card"><div class="kpi-label">Fleet Healthy</div><div class="kpi-value teal">{healthy_trucks}/{len(fleet) if fleet else 3}</div></div>
        <div class="kpi-card"><div class="kpi-label">AI Decisions</div><div class="kpi-value teal">{ai_decisions}</div></div>
    </div>
    """, unsafe_allow_html=True)

    col_feed, col_fleet = st.columns([2, 1])

    with col_feed:
        st.markdown('<div class="panel-title">🗺️ Live Map — Trucks &amp; Active Orders</div>', unsafe_allow_html=True)
        try:
            active_orders = requests.get(f"{BACKEND_URL}/orders/active", timeout=8).json()
        except Exception:
            active_orders = {}

        map_points = []
        for truck_id, info in fleet.items():
            status = info["assessment"]["status"]
            color = {"healthy": [20, 184, 166], "warning": [245, 158, 11], "critical": [239, 68, 68]}.get(status, [148, 163, 184])
            map_points.append({"lat": info["lat"], "lon": info["lon"], "label": f"{truck_id} ({status})", "color": color, "radius": 220})
        for order_id, order in active_orders.items():
            map_points.append({"lat": order["lat"], "lon": order["lon"], "label": f"Order {order_id} -> {order['driver_id']}", "color": [59, 130, 246], "radius": 140})

        if map_points:
            df = pd.DataFrame(map_points)
            layer = pdk.Layer(
                "ScatterplotLayer", df, get_position=["lon", "lat"],
                get_fill_color="color", get_radius="radius", pickable=True,
                opacity=0.85, stroked=True, get_line_color=[15, 23, 42], line_width_min_pixels=1,
            )
            view = pdk.ViewState(latitude=12.98, longitude=77.60, zoom=10.2, pitch=0)
            st.pydeck_chart(pdk.Deck(
                layers=[layer], initial_view_state=view,
                map_provider="carto", map_style="dark",
                tooltip={"text": "{label}"},
            ), use_container_width=True)
            st.caption("🟦 Active orders in transit · 🟩 Healthy truck · 🟧 Warning · 🟥 Critical")
        else:
            st.info("Map will populate once the first autonomous cycle runs (~8s).")

        st.markdown('<div class="panel-title" style="margin-top:18px;">📡 Agent Activity</div>', unsafe_allow_html=True)
        if not events:
            st.info("Waiting for first autonomous cycle (~8s after backend starts)...")
        icon_map = {"order_assigned": "📦", "delay_predicted": "⏱️", "fleet_alert": "🔧", "coordinator_decision": "🤖", "order_delivered": "✅", "email_sent": "📧"}
        for ev in events[:20]:
            age_sec = int(time.time() - ev["timestamp"])
            icon = icon_map.get(ev["type"], "•")
            st.markdown(
                f"""<div class="feed-card {ev['type']}">
                    <div class="feed-time">{icon}  {age_sec}s ago  ·  {ev['type'].replace('_',' ').upper()}</div>
                    <div class="feed-summary">{ev['summary']}</div>
                </div>""",
                unsafe_allow_html=True,
            )

    with col_fleet:
        st.markdown('<div class="panel-title">🚛 Fleet Status</div>', unsafe_allow_html=True)
        for vehicle_id, info in fleet.items():
            status = info["assessment"]["status"]
            st.markdown(
                f"""<div class="fleet-card">
                    <div><span class="status-dot dot-{status}"></span><span class="fleet-id">{vehicle_id}</span></div>
                    <span class="status-text {status}">{status}</span>
                </div>""",
                unsafe_allow_html=True,
            )
        if not fleet:
            st.caption("No fleet data yet.")

# =========================================================
# MANUAL TAB
# =========================================================
with manual_tab:
    r_tab, d_tab, a_tab = st.tabs(["Route Optimization", "Delay Prediction", "Delivery Assignment"])

    with r_tab:
        col1, col2 = st.columns(2)
        with col1:
            origin_lat = st.number_input("Origin latitude", value=12.9757, format="%.4f")
            origin_lon = st.number_input("Origin longitude", value=77.6086, format="%.4f")
        with col2:
            dest_lat = st.number_input("Destination latitude", value=13.1986, format="%.4f")
            dest_lon = st.number_input("Destination longitude", value=77.7066, format="%.4f")

        if st.button("Get optimized route", type="primary"):
            payload = {"coordinates": [[origin_lon, origin_lat], [dest_lon, dest_lat]]}
            try:
                r = requests.post(f"{BACKEND_URL}/route", json=payload, timeout=20)
                r.raise_for_status()
                data = r.json()
                c1, c2, c3 = st.columns(3)
                c1.metric("Distance", f"{data['distance_km']} km")
                c2.metric("ETA", f"{data['estimated_duration_min']} min")
                c3.metric("Fuel cost", f"₹{data['estimated_fuel_cost']}")
                coords = data["geometry"]["coordinates"]
                path_df = pd.DataFrame({"path": [[[lon, lat] for lon, lat in coords]]})
                layer = pdk.Layer("PathLayer", path_df, get_path="path", get_width=4,
                                   get_color=[20, 184, 166], width_min_pixels=3)
                view = pdk.ViewState(latitude=(origin_lat + dest_lat) / 2,
                                      longitude=(origin_lon + dest_lon) / 2, zoom=9)
                st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view,
                                          map_provider="carto", map_style="dark"))
            except Exception as e:
                st.error(f"Route request failed: {e}")

    with d_tab:
        c1, c2, c3 = st.columns(3)
        distance_km = c1.number_input("Distance (km)", value=25.0)
        hour_of_day = c2.slider("Hour of day", 0, 23, 9)
        day_of_week = c3.selectbox("Day of week", options=list(range(7)),
                                    format_func=lambda d: ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][d])
        c4, c5 = st.columns(2)
        traffic_factor = c4.slider("Traffic factor", 0.8, 2.5, 1.3)
        avg_speed = c5.slider("Average speed (km/h)", 8, 80, 35)
        weather = st.selectbox("Weather condition", ["clear", "rain", "storm", "fog"])

        if st.button("Predict delay", type="primary"):
            payload = {"distance_km": distance_km, "hour_of_day": hour_of_day,
                       "day_of_week": day_of_week, "traffic_factor": traffic_factor,
                       "avg_speed_kmph": avg_speed, "weather_condition": weather}
            try:
                r = requests.post(f"{BACKEND_URL}/delay", json=payload, timeout=15)
                r.raise_for_status()
                data = r.json()
                st.metric("Predicted delay", f"{data['predicted_delay_minutes']} min")
                st.markdown(f'<span class="badge badge-{data["risk_level"]}">{data["risk_level"].upper()} RISK</span>',
                            unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Prediction failed: {e}")

    with a_tab:
        st.caption("Demo with 3 drivers and 4 orders around Bangalore.")
        drivers = [
            {"id": "D1", "lat": 12.9716, "lon": 77.5946, "capacity_kg": 100},
            {"id": "D2", "lat": 12.9352, "lon": 77.6146, "capacity_kg": 60},
            {"id": "D3", "lat": 13.0350, "lon": 77.5970, "capacity_kg": 80},
        ]
        orders = [
            {"id": "O1", "lat": 12.9750, "lon": 77.6000, "weight_kg": 40, "priority": 2},
            {"id": "O2", "lat": 12.9400, "lon": 77.6200, "weight_kg": 30, "priority": 1},
            {"id": "O3", "lat": 13.0300, "lon": 77.6000, "weight_kg": 50, "priority": 3},
            {"id": "O4", "lat": 12.9800, "lon": 77.5800, "weight_kg": 70, "priority": 1},
        ]
        st.write("Drivers", pd.DataFrame(drivers))
        st.write("Orders", pd.DataFrame(orders))
        if st.button("Run assignment", type="primary"):
            try:
                r = requests.post(f"{BACKEND_URL}/assign", json={"drivers": drivers, "orders": orders}, timeout=15)
                r.raise_for_status()
                st.write(pd.DataFrame(r.json()))
            except Exception as e:
                st.error(f"Assignment failed: {e}")
