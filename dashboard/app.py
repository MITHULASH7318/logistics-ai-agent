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
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&family=Rajdhani:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root {
    --bg:#120F0C; --panel:#1E1A16CC; --panel-2:#191512; --border:#372E26;
    --gold:#D4A94E; --emerald:#3FA96C; --rust:#D6564A; --amber:#E0A458; --terracotta:#E0793C; --mauve:#C77DA0;
    --text:#F2ECE1; --muted:#A99C8C;
}
@keyframes fadeUp { 0%{opacity:0; transform:translateY(12px);} 100%{opacity:1; transform:translateY(0);} }
@keyframes pulse { 0%{opacity:1;} 50%{opacity:0.25;} 100%{opacity:1;} }
@keyframes glowRing { 0%{box-shadow:0 0 0 0 rgba(212,169,78,0.45);} 70%{box-shadow:0 0 0 8px rgba(212,169,78,0);} 100%{box-shadow:0 0 0 0 rgba(212,169,78,0);} }
@keyframes radarSpin { 0%{transform:rotate(0deg);} 100%{transform:rotate(360deg);} }
@keyframes roadDash { 0%{background-position:0 0;} 100%{background-position:-80px 0;} }
@keyframes truckDrive { 0%{transform:translateX(-8px);} 50%{transform:translateX(6px);} 100%{transform:translateX(-8px);} }
@keyframes neonPulse { 0%,100%{text-shadow:0 0 6px rgba(212,169,78,0.55), 0 0 16px rgba(212,169,78,0.25);} 50%{text-shadow:0 0 10px rgba(212,169,78,0.8), 0 0 24px rgba(212,169,78,0.4);} }
html, body, [class*="css"] { font-family:'Rajdhani', sans-serif; font-weight:500; }
[data-testid="stAppViewContainer"] { background:radial-gradient(ellipse 80% 50% at 20% -10%, #D4A94E1a, transparent), radial-gradient(ellipse 60% 40% at 90% 0%, #3FA96C1a, transparent), var(--bg); }
.block-container { padding-top:1.5rem; padding-bottom:2rem; max-width:1400px; }
.ct-header { position:relative; overflow:hidden; display:flex; justify-content:space-between; align-items:center; padding:22px 28px; background:linear-gradient(135deg, #191512ee, #1E1A16ee); border:1px solid var(--border); border-radius:16px; margin-bottom:4px; animation:fadeUp .5s ease both; }
.ct-header::before { content:''; position:absolute; top:-60%; right:-10%; width:260px; height:260px; border-radius:50%; background:conic-gradient(from 0deg, transparent 0deg, #D4A94E33 20deg, transparent 60deg, transparent 360deg); animation:radarSpin 4s linear infinite; pointer-events:none; }
.road-divider { height:6px; background-image:repeating-linear-gradient(90deg, var(--gold) 0 22px, transparent 22px 40px); background-size:80px 6px; animation:roadDash 1.4s linear infinite; border-radius:3px; margin-bottom:20px; opacity:0.55; }
.ct-brand-row { display:flex; align-items:center; gap:12px; z-index:1; }
.ct-truck { font-size:1.4rem; display:inline-block; animation:truckDrive 2.2s ease-in-out infinite; }
.ct-brand { font-family:'Orbitron', sans-serif; font-weight:900; font-size:1.55rem; letter-spacing:0.01em; background:linear-gradient(90deg, var(--gold), var(--terracotta), var(--emerald), var(--gold)); background-size:250% auto; -webkit-background-clip:text; background-clip:text; color:transparent; animation:gradientShift 5s linear infinite; }
@keyframes gradientShift { 0%{background-position:0% 50%;} 100%{background-position:200% 50%;} }
.ct-sub { font-family:'JetBrains Mono', monospace; font-size:0.7rem; color:var(--muted); margin-top:5px; letter-spacing:0.03em; z-index:1; }
.live-pill { z-index:1; display:flex; align-items:center; gap:8px; background:#120F0C; border:1px solid var(--gold); border-radius:999px; padding:7px 16px; font-family:'JetBrains Mono', monospace; font-size:0.75rem; color:var(--gold); font-weight:600; }
.live-dot { width:8px; height:8px; border-radius:50%; background:var(--gold); animation:pulse 1.6s infinite, glowRing 1.6s infinite; }
.kpi-row { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-bottom:22px; }
.kpi-card { background:var(--panel); backdrop-filter:blur(10px); border:1px solid var(--border); border-radius:14px; padding:18px 20px; animation:fadeUp .5s ease both; transition:transform .25s ease, box-shadow .25s ease, border-color .25s ease; }
.kpi-card:hover { transform:translateY(-4px); border-color:var(--gold); box-shadow:0 10px 28px rgba(212,169,78,0.18); }
.kpi-row .kpi-card:nth-child(1){animation-delay:.03s} .kpi-row .kpi-card:nth-child(2){animation-delay:.09s} .kpi-row .kpi-card:nth-child(3){animation-delay:.15s} .kpi-row .kpi-card:nth-child(4){animation-delay:.21s}
.kpi-label { font-family:'JetBrains Mono', monospace; font-size:0.66rem; color:var(--muted); text-transform:uppercase; letter-spacing:0.09em; }
.kpi-value { font-family:'Orbitron', sans-serif; font-size:2rem; font-weight:700; color:var(--text); margin-top:8px; }
.kpi-value.teal { color:var(--gold); animation:neonPulse 2.4s ease-in-out infinite; } .kpi-value.amber { color:var(--amber); } .kpi-value.red { color:var(--rust); }
.panel-title { font-family:'Rajdhani', sans-serif; font-weight:700; font-size:1.15rem; color:var(--text); margin-bottom:4px; display:flex; align-items:center; gap:8px; text-transform:uppercase; letter-spacing:0.03em; }
.panel-title::after { content:''; display:block; width:38px; height:2.5px; background:linear-gradient(90deg, var(--gold), var(--terracotta)); margin:8px 0 14px 0; border-radius:2px; }
.feed-card { background:var(--panel); backdrop-filter:blur(8px); border:1px solid var(--border); border-left:3px solid var(--gold); border-radius:10px; padding:12px 15px; margin-bottom:8px; animation:fadeUp .45s ease both; transition:transform .2s ease, border-color .2s ease; }
.feed-card:hover { transform:translateX(4px); border-color:var(--gold); }
.feed-card:nth-of-type(1){animation-delay:.02s} .feed-card:nth-of-type(2){animation-delay:.06s} .feed-card:nth-of-type(3){animation-delay:.10s} .feed-card:nth-of-type(4){animation-delay:.14s} .feed-card:nth-of-type(5){animation-delay:.18s} .feed-card:nth-of-type(6){animation-delay:.22s} .feed-card:nth-of-type(7){animation-delay:.26s} .feed-card:nth-of-type(8){animation-delay:.30s}
.feed-card.order_assigned { border-left-color:var(--gold); }
.feed-card.delay_predicted { border-left-color:var(--terracotta); }
.feed-card.fleet_alert { border-left-color:var(--rust); background:#1F1210cc; }
.feed-card.coordinator_decision { border-left-color:var(--emerald); background:#101A15cc; }
.feed-card.order_delivered { border-left-color:#6FBF73; background:#121A12cc; }
.feed-card.email_sent { border-left-color:var(--mauve); background:#1A1219cc; }
.feed-time { font-family:'JetBrains Mono', monospace; font-size:0.67rem; color:var(--muted); }
.feed-summary { font-family:'Rajdhani', sans-serif; font-size:0.95rem; color:var(--text); margin-top:3px; font-weight:600; }
.fleet-card { background:var(--panel); backdrop-filter:blur(8px); border:1px solid var(--border); border-radius:12px; padding:15px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center; animation:fadeUp .5s ease both; transition:transform .2s ease, box-shadow .2s ease; }
.fleet-card:hover { transform:translateY(-2px); box-shadow:0 8px 20px rgba(0,0,0,0.35); }
.fleet-id { font-family:'JetBrains Mono', monospace; font-weight:600; color:var(--text); font-size:0.92rem; }
.status-dot { width:10px; height:10px; border-radius:50%; display:inline-block; margin-right:9px; }
.dot-healthy { background:var(--emerald); } .dot-warning { background:var(--amber); } .dot-critical { background:var(--rust); animation:pulse 1s infinite, glowRing 1.2s infinite; }
.status-text { font-family:'JetBrains Mono', monospace; font-size:0.72rem; font-weight:600; text-transform:uppercase; letter-spacing:0.04em; }
.status-text.healthy { color:var(--emerald); } .status-text.warning { color:var(--amber); } .status-text.critical { color:var(--rust); }
.badge { display:inline-block; padding:4px 12px; border-radius:999px; font-family:'JetBrains Mono', monospace; font-size:0.7rem; font-weight:600; letter-spacing:0.04em; }
.badge-low { background:#101A15; color:var(--emerald); border:1px solid var(--emerald); }
.badge-medium { background:#1F1A10; color:var(--amber); border:1px solid var(--amber); }
.badge-high { background:#1F1210; color:var(--rust); border:1px solid var(--rust); animation:pulse 1.4s infinite; }
div[data-testid="stTabs"] button { font-family:'Rajdhani', sans-serif; font-weight:700; font-size:1.02rem; text-transform:uppercase; letter-spacing:0.03em; transition:color .2s ease; }
div[data-testid="stTabs"] [aria-selected="true"] { color:var(--gold) !important; }
div[data-baseweb="tab-highlight"] { background-color:var(--gold) !important; transition:all .3s cubic-bezier(0.4,0,0.2,1) !important; }
button[kind="primary"] { transition:transform .15s ease, box-shadow .15s ease !important; font-family:'Rajdhani', sans-serif !important; font-weight:700 !important; }
button[kind="primary"]:hover { transform:scale(1.03); box-shadow:0 4px 14px rgba(212,169,78,0.3); }
</style>
""", unsafe_allow_html=True)

# ---------------- Header ----------------
st.markdown(f"""
<div class="ct-header">
    <div class="ct-brand-row">
        <span class="ct-truck">🚚</span>
        <div>
            <div class="ct-brand">LINE·OPS CONTROL TOWER</div>
            <div class="ct-sub">AUTONOMOUS LOGISTICS AGENT NETWORK — BACKEND {BACKEND_URL}</div>
        </div>
    </div>
    <div class="live-pill"><span class="live-dot"></span>SYSTEM LIVE</div>
</div>
""", unsafe_allow_html=True)
st.markdown('<div class="road-divider"></div>', unsafe_allow_html=True)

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