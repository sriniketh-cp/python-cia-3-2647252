import base64
from datetime import datetime, timedelta
import io
import os
import random
import altair as alt
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

# ---------------------------------------------------------
# 1. PAGE CONFIG, THEME TOKENS & BRANDING HELPERS
# ---------------------------------------------------------
LOGO_PATH = "christ_university_image.jpg"

st.set_page_config(
    page_title="ChristCommute Pool | Campus Mobility Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Minimal, safe CSS for executive spacing, card elevation & typography polish
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2.25rem;
            padding-bottom: 2.5rem;
            max-width: 1460px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.8rem;
            font-weight: 700;
            letter-spacing: -0.02em;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: rgba(17, 24, 39, 0.82);
            border: 1.5px solid rgba(99, 155, 255, 0.45) !important;
            border-radius: 14px;
            box-shadow: 0 4px 24px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(59, 130, 246, 0.08);
        }
        /* Accent the very first bordered container on the page (the executive header) */
        div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"]:first-child {
            border: 2px solid rgba(99, 155, 255, 0.7) !important;
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.97) 0%, rgba(30, 41, 59, 0.95) 100%) !important;
            box-shadow: 0 6px 32px rgba(0, 0, 0, 0.6), 0 0 0 1px rgba(59, 130, 246, 0.18), inset 0 1px 0 rgba(255,255,255,0.05);
        }
        button[data-baseweb="tab"] {
            font-weight: 600;
            padding-top: 0.55rem;
            padding-bottom: 0.55rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# Unified Plotly Dark Theme (used strictly for specialized visuals: Sunburst, Gauge, Funnel)
CHART_THEME = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=28, b=10),
    font=dict(size=12, color="#E5E7EB"),
)

# Unified Matplotlib Dark Palette matching .streamlit/config.toml
MPL_PALETTE = {
    "bg": "#111827",
    "text": "#F3F4F6",
    "muted": "#9CA3AF",
    "grid": "#334155",
    "blue": "#3B82F6",
    "cyan": "#06B6D4",
    "emerald": "#10B981",
    "amber": "#F59E0B",
    "rose": "#F43F5E",
}


def apply_mpl_dark_style(fig: plt.Figure, ax: plt.Axes) -> None:
    """Applies cohesive dark-mode styling and clean spines to Matplotlib axes."""
    fig.patch.set_alpha(0.0)
    ax.set_facecolor((0.067, 0.094, 0.153, 0.35))
    ax.tick_params(colors=MPL_PALETTE["muted"], labelsize=9)
    ax.xaxis.label.set_color(MPL_PALETTE["text"])
    ax.yaxis.label.set_color(MPL_PALETTE["text"])
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color((0.58, 0.64, 0.72, 0.3))


def render_mpl_chart(fig: plt.Figure) -> None:
    """Renders a Matplotlib figure as an inline base64 PNG data URI so it never depends on /media/ HTTP fetches."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    st.image(f"data:image/png;base64,{encoded}", width="stretch")


def style_altair_chart(chart: alt.Chart, height: int = 330) -> alt.Chart:
    """Applies unified dark theme and clean typography to Altair Vega-Lite charts."""
    return (
        chart.properties(height=height)
        .configure(background="transparent")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor="#CBD5E1",
            titleColor="#E2E8F0",
            gridColor="rgba(148, 163, 184, 0.14)",
            domainColor="rgba(148, 163, 184, 0.3)",
            tickColor="rgba(148, 163, 184, 0.3)",
            labelFontSize=11,
            titleFontSize=12,
        )
        .configure_legend(
            labelColor="#E2E8F0",
            titleColor="#94A3B8",
            labelFontSize=11,
            titleFontSize=11,
        )
    )


def _round_corners_rgba(img: Image.Image, radius: int, dark_bg: bool = True) -> str:
    """Rounds image corners, optionally compositing on dark background, returns inline PNG data URI."""
    rgba = img.convert("RGBA")
    # Composite the logo onto the dark header background so the white JPEG bg blends seamlessly
    if dark_bg:
        bg = Image.new("RGBA", rgba.size, (15, 23, 42, 255))  # matches --backgroundColor
        # Simple white→transparent conversion: pixels close to white become transparent
        r, g, b, a = rgba.split()
        r_arr = np.array(r, dtype=np.uint16)
        g_arr = np.array(g, dtype=np.uint16)
        b_arr = np.array(b, dtype=np.uint16)
        # Whiteness = average of channels; near-white pixels get low alpha
        whiteness = (r_arr.astype(np.uint16) + g_arr + b_arr) // 3
        alpha_arr = np.clip(255 - (whiteness.astype(np.int32) - 160) * 4, 0, 255).astype(np.uint8)
        new_alpha = Image.fromarray(alpha_arr, mode="L")
        rgba.putalpha(new_alpha)
        bg.paste(rgba, mask=rgba.split()[3])
        rgba = bg
    # Rounded corner mask
    mask = Image.new("L", rgba.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([(0, 0), rgba.size], radius=radius, fill=255)
    rgba.putalpha(mask)
    buf = io.BytesIO()
    rgba.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


@st.cache_data
def load_brand_assets(logo_path: str) -> dict | None:
    """Auto-crops whitespace from the CHRIST University logo for header and sidebar badges."""
    if not os.path.exists(logo_path):
        return None
    raw = Image.open(logo_path).convert("RGB")
    arr = np.array(raw)
    non_white = np.any(arr < 242, axis=2)
    ys, xs = np.where(non_white)
    if len(xs) == 0 or len(ys) == 0:
        return None

    pad_x, pad_y = 22, 16
    x0 = max(0, int(xs.min()) - pad_x)
    y0 = max(0, int(ys.min()) - pad_y)
    x1 = min(raw.width, int(xs.max()) + pad_x)
    y1 = min(raw.height, int(ys.max()) + pad_y)
    wordmark = raw.crop((x0, y0, x1, y1))

    # Extract the circular crest portion on the left for compact icon slots
    crest_size = int((y1 - y0) * 0.88)
    crest_box = (x0, y0, min(raw.width, x0 + crest_size), min(raw.height, y0 + crest_size))
    crest = raw.crop(crest_box)

    return {
        "wordmark": _round_corners_rgba(wordmark, radius=18),
        "crest": _round_corners_rgba(crest, radius=crest.width // 2),
    }


# ---------------------------------------------------------
# 2. DOMAIN DATA & 18-COLUMN CSV DATASET ENGINE
# ---------------------------------------------------------
DATASET_PATH = "christ_commute_dataset.csv"

CAMPUS_GATES = [
    "Gate 1 (Hosur Road Main)",
    "Gate 2 (SG Palya)",
    "Gate 3 (Audi Back Gate)",
    "Kengeri Campus Gate",
    "BGR Campus Gate",
]

DAYS_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

ROUTES = {
    "Trinity Metro Station": {"dist_km": 5.2, "solo_fare": 120},
    "Koramangala (Forum / Sony World)": {"dist_km": 3.1, "solo_fare": 90},
    "Indiranagar 100ft Road": {"dist_km": 7.8, "solo_fare": 180},
    "BTM Layout / Silk Board": {"dist_km": 4.5, "solo_fare": 110},
    "Cubbon Park / MG Road Metro": {"dist_km": 6.0, "solo_fare": 150},
    "Electronic City Phase 1": {"dist_km": 14.5, "solo_fare": 280},
    "Jayanagar 4th Block": {"dist_km": 4.2, "solo_fare": 110},
}

VEHICLES = {
    "Auto Rickshaw": 3,
    "Mini Cab": 4,
    "SUV / XL Pool": 6,
}

DEPARTMENTS = ["MCA", "MSc Data Science", "BTech CSE", "BBA / BCom", "MBA"]


def generate_campus_dataset(n_rows: int = 220) -> pd.DataFrame:
    """Generates a realistic 18-column CHRIST University mobility dataset."""
    random.seed(42)
    peak_hours = [8, 8, 9, 9, 12, 13, 15, 16, 16, 16, 17, 17, 18]
    records = []
    base_date = datetime.now() - timedelta(days=13)

    for i in range(1, n_rows + 1):
        day_offset = random.randint(0, 13)
        hour = random.choice(peak_hours)
        minute = random.choice([0, 10, 15, 20, 30, 40, 45, 50])
        ts = (base_date + timedelta(days=day_offset)).replace(
            hour=hour, minute=minute, second=0
        )

        gate = random.choices(
            CAMPUS_GATES, weights=[0.38, 0.30, 0.14, 0.10, 0.08], k=1
        )[0]
        dest = random.choice(list(ROUTES.keys()))
        vehicle = random.choices(
            list(VEHICLES.keys()), weights=[0.50, 0.35, 0.15], k=1
        )[0]
        cap = VEHICLES[vehicle]
        riders = random.randint(2, cap)
        solo_fare = ROUTES[dest]["solo_fare"]
        split_fare = round(solo_fare / riders, 1)
        savings_per_rider = round(solo_fare - split_fare, 1)
        dist_km = ROUTES[dest]["dist_km"]
        co2_saved = round((riders - 1) * dist_km * 0.19, 2)

        if hour >= 16:
            pool_type = random.choices(
                ["Open to All", "Female Only", "Male Only"],
                weights=[0.45, 0.42, 0.13],
                k=1,
            )[0]
        else:
            pool_type = random.choices(
                ["Open to All", "Female Only", "Male Only"],
                weights=[0.62, 0.25, 0.13],
                k=1,
            )[0]

        records.append(
            {
                "trip_id": f"CC-{1000 + i}",
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "day_of_week": DAYS_ORDER[ts.weekday() % 6],
                "hour": hour,
                "gate": gate,
                "destination": dest,
                "department": random.choice(DEPARTMENTS),
                "vehicle_type": vehicle,
                "capacity": cap,
                "riders_joined": riders,
                "open_seats": cap - riders,
                "solo_fare_inr": solo_fare,
                "split_fare_inr": split_fare,
                "fare_saved_inr": savings_per_rider,
                "distance_km": dist_km,
                "co2_saved_kg": co2_saved,
                "pool_type": pool_type,
                "status": "Active"
                if (cap - riders) > 0 and i > n_rows - 15
                else "Completed",
            }
        )

    df = pd.DataFrame(records)
    df.to_csv(DATASET_PATH, index=False)
    return df


def load_dataset() -> pd.DataFrame:
    """Loads persisted commute CSV or generates a fresh 220-row dataset."""
    if not os.path.exists(DATASET_PATH):
        return generate_campus_dataset()
    return pd.read_csv(DATASET_PATH)


@st.cache_data(ttl=300)
def fetch_live_campus_weather() -> dict:
    """Fetches live Bengaluru campus atmospheric telemetry via Open-Meteo."""
    try:
        url = (
            "https://api.open-meteo.com/v1/forecast"
            "?latitude=12.9345&longitude=77.6060&current_weather=true"
        )
        data = requests.get(url, timeout=3).json()["current_weather"]
        is_rain = data["weathercode"] >= 51
        return {
            "temp": f"{data['temperature']} °C",
            "wind": f"{data['windspeed']} km/h",
            "condition": "Rain Surge" if is_rain else "Clear Sky",
            "is_rain": is_rain,
        }
    except Exception:
        return {
            "temp": "24.2 °C",
            "wind": "9.5 km/h",
            "condition": "Clear Sky",
            "is_rain": False,
        }


def compute_fare_estimate(
    destination: str, vehicle_type: str, riders: int, rain_surge: bool = False
) -> dict:
    """Computes split fare, savings, CO2 offset, and cost efficiency score."""
    route = ROUTES[destination]
    capacity = VEHICLES[vehicle_type]
    surge_multiplier = 1.15 if rain_surge else 1.0
    solo_fare = round(route["solo_fare"] * surge_multiplier, 1)
    split_fare = round(solo_fare / riders, 1)
    savings_inr = round(solo_fare - split_fare, 1)
    savings_pct = round((savings_inr / solo_fare) * 100, 1) if solo_fare else 0.0
    utilization_pct = round((riders / capacity) * 100, 1)
    efficiency_score = round(0.7 * savings_pct + 0.3 * utilization_pct, 1)
    co2_saved = round((riders - 1) * route["dist_km"] * 0.19, 2)
    return {
        "solo_fare": solo_fare,
        "split_fare": split_fare,
        "savings_inr": savings_inr,
        "savings_pct": savings_pct,
        "utilization_pct": utilization_pct,
        "efficiency_score": efficiency_score,
        "co2_saved": co2_saved,
        "capacity": capacity,
        "dist_km": route["dist_km"],
    }


def build_efficiency_gauge(efficiency_score: float) -> go.Figure:
    """Builds a Plotly gauge chart for the simulated Cost Efficiency Score."""
    bar_color = "#10B981" if efficiency_score >= 75 else "#3B82F6"
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number+delta",
            value=efficiency_score,
            number={"suffix": " / 100", "font": {"size": 28}},
            delta={
                "reference": 75,
                "increasing": {"color": "#10B981"},
                "decreasing": {"color": "#F43F5E"},
            },
            title={"text": "Cost Efficiency Score (Target ≥ 75)", "font": {"size": 14}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1},
                "bar": {"color": bar_color, "thickness": 0.3},
                "bgcolor": "rgba(15, 23, 42, 0.4)",
                "borderwidth": 1,
                "bordercolor": "rgba(148, 163, 184, 0.25)",
                "steps": [
                    {"range": [0, 40], "color": "rgba(244, 63, 94, 0.22)"},
                    {"range": [40, 75], "color": "rgba(245, 158, 11, 0.22)"},
                    {"range": [75, 100], "color": "rgba(16, 185, 129, 0.22)"},
                ],
                "threshold": {
                    "line": {"color": "#F59E0B", "width": 3},
                    "thickness": 0.8,
                    "value": 75,
                },
            },
        )
    )
    fig.update_layout(**CHART_THEME, height=270)
    return fig


def build_pool_funnel(df_scope: pd.DataFrame, mode: str) -> tuple[go.Figure, dict]:
    """Builds a strictly monotonic pool conversion or seat capture funnel from filtered trips."""
    m2 = df_scope[df_scope["riders_joined"] >= 2]
    m3 = m2[(m2["riders_joined"] / m2["capacity"]) >= 0.75]
    m4 = m3[m3["open_seats"] == 0]
    m5 = m4[m4["status"] == "Completed"]

    if mode == "Seat & Fare Capture":
        stages = [
            "Total Seat Capacity",
            "Seats Booked (Riders)",
            "Seats in ≥75% Fill Pools",
            "Seats in 100% Full Pools",
            "Settled Full-Pool Seats",
        ]
        values = [
            int(df_scope["capacity"].sum()),
            int(df_scope["riders_joined"].sum()),
            int(m3["riders_joined"].sum()),
            int(m4["riders_joined"].sum()),
            int(m5["riders_joined"].sum()),
        ]
    else:
        stages = [
            "Pools Initiated",
            "Shared Pools (2+ Riders)",
            "SLA Target (≥75% Filled)",
            "Full Capacity (0 Open Seats)",
            "Completed at Full Capacity",
        ]
        values = [len(df_scope), len(m2), len(m3), len(m4), len(m5)]

    fig = go.Figure(
        go.Funnel(
            y=stages,
            x=values,
            textposition="inside",
            textinfo="value+percent initial+percent previous",
            opacity=0.9,
            marker={
                "color": ["#3B82F6", "#06B6D4", "#10B981", "#22C55E", "#14B8A6"],
                "line": {"width": 1, "color": "rgba(255,255,255,0.18)"},
            },
            connector={"line": {"color": "rgba(148, 163, 184, 0.35)", "width": 1.5}},
        )
    )
    fig.update_layout(**CHART_THEME, height=340)

    end_to_end_pct = round((values[-1] / values[0]) * 100, 1) if values[0] > 0 else 0.0
    total_solo_potential = float((df_scope["solo_fare_inr"] * df_scope["riders_joined"]).sum())
    total_pooled_spend = float((df_scope["split_fare_inr"] * df_scope["riders_joined"]).sum())
    summary = {
        "end_to_end_pct": end_to_end_pct,
        "solo_potential": int(round(total_solo_potential)),
        "pooled_spend": int(round(total_pooled_spend)),
        "total_student_savings": int(round(total_solo_potential - total_pooled_spend)),
        "unfilled_seats": int(df_scope["open_seats"].sum()),
    }
    return fig, summary


# ---------------------------------------------------------
# 3. SIDEBAR: BRANDING, MULTI-DIMENSIONAL SLICERS & DATA CONTROLS
# ---------------------------------------------------------
brand = load_brand_assets(LOGO_PATH)
if brand is not None:
    st.logo(brand["wordmark"], size="large", icon_image=brand["crest"])

df_raw = load_dataset()

with st.sidebar:
    st.header("🎛️ Mobility Slicers")
    st.caption("Real-time filters across Matplotlib, Altair & Plotly visuals")

    selected_gates = st.multiselect(
        "Pickup Campus Gate",
        options=CAMPUS_GATES,
        default=CAMPUS_GATES,
    )

    selected_days = st.multiselect(
        "Day of Week",
        options=DAYS_ORDER,
        default=DAYS_ORDER,
    )

    hour_range = st.slider(
        "Campus Hour Window (24h)",
        min_value=8,
        max_value=18,
        value=(8, 18),
        format="%d:00",
    )

    selected_depts = st.multiselect(
        "Academic Department",
        options=DEPARTMENTS,
        default=DEPARTMENTS,
    )

    selected_pool = st.segmented_control(
        "Pool Safety Category",
        options=["All", "Open to All", "Female Only", "Male Only"],
        default="All",
    )

    max_budget = st.slider(
        "Max Split Fare Cap (₹)",
        min_value=20,
        max_value=300,
        value=300,
        step=10,
    )

    only_open_seats = st.toggle("Only Pools with Open Seats", value=False)

    st.divider()
    st.subheader("📂 Dataset Management")

    uploaded_csv = st.file_uploader("Upload Custom CSV", type=["csv"])
    if uploaded_csv is not None:
        pd.read_csv(uploaded_csv).to_csv(DATASET_PATH, index=False)
        st.success("Dataset updated!")
        st.rerun()

    st.download_button(
        label="⬇️ Export Filtered CSV",
        data=df_raw.to_csv(index=False).encode("utf-8"),
        file_name="christ_commute_filtered.csv",
        mime="text/csv",
        width="stretch",
    )

    if st.button("🔄 Regenerate Dataset (220 Rows)", width="stretch"):
        generate_campus_dataset(220)
        st.rerun()

    st.divider()
    st.caption("Stack: **Matplotlib (4)** · **Altair (5)** · **Plotly (3)**")


# Apply All Filters
df = df_raw[
    (df_raw["gate"].isin(selected_gates))
    & (df_raw["day_of_week"].isin(selected_days))
    & (df_raw["hour"].between(hour_range[0], hour_range[1]))
    & (df_raw["department"].isin(selected_depts))
    & (df_raw["split_fare_inr"] <= max_budget)
].copy()

if selected_pool and selected_pool != "All":
    df = df[df["pool_type"] == selected_pool]

if only_open_seats:
    df = df[df["open_seats"] > 0]


# ---------------------------------------------------------
# 4. EXECUTIVE HEADER WITH CHRIST UNIVERSITY BRANDING & TELEMETRY
# ---------------------------------------------------------
weather = fetch_live_campus_weather()

# Top accent ribbon above the main header card
st.markdown(
    """
    <div style="
        display:flex; align-items:center; gap:10px;
        background: linear-gradient(90deg, #1e3a8a 0%, #1d4ed8 55%, #0f172a 100%);
        border-radius: 12px 12px 0 0;
        padding: 6px 20px 6px 20px;
        margin-bottom: -2px;
        font-size: 0.72rem; font-weight: 600;
        letter-spacing: 0.08em; color: #bfdbfe;
        border: 2px solid rgba(99,155,255,0.7);
        border-bottom: none;
    ">
        🎓 &nbsp; CHRIST (Deemed to be University) — Official Campus Mobility Dashboard &nbsp;|&nbsp;
        📅 &nbsp; Real-Time ESG &amp; Gate Telemetry &nbsp;|&nbsp; Bangalore Campus
    </div>
    """,
    unsafe_allow_html=True,
)

with st.container(border=True):
    # Rounded top corners removed (ribbon is attached above)
    st.markdown(
        "<style>div[data-testid='stVerticalBlock']>div[data-testid='stVerticalBlockBorderWrapper']:first-of-type{"
        "border-top-left-radius:0!important;border-top-right-radius:0!important;border-top:none!important;}</style>",
        unsafe_allow_html=True,
    )
    h_logo, h_title, h_weather = st.columns([0.95, 2.25, 1.35], vertical_alignment="center")

    with h_logo:
        if brand is not None:
            st.image(brand["wordmark"], width="stretch")
        else:
            st.markdown(
                "<div style='text-align:center;font-size:2rem;padding:10px;'>🎓</div>",
                unsafe_allow_html=True,
            )

    with h_title:
        st.markdown(
            "<h1 style='margin:0;padding:0;font-size:2.1rem;font-weight:800;"
            "background:linear-gradient(90deg,#93c5fd,#60a5fa,#3b82f6);-webkit-background-clip:text;"
            "-webkit-text-fill-color:transparent;'>ChristCommute Pool</h1>",
            unsafe_allow_html=True,
        )
        st.caption(
            "🏛 Campus Mobility Intelligence · Gate Congestion & ESG Telemetry · Hosur Road, Bengaluru"
        )
        st.caption(
            f"📌 **Active Scope:** {len(df):,} of {len(df_raw):,} trips · "
            f"{len(selected_gates)}/{len(CAMPUS_GATES)} gates · "
            f"{hour_range[0]:02d}:00–{hour_range[1]:02d}:00"
        )

    with h_weather:
        with st.container(border=True):
            surge_tag = "⚠️ Surge Active" if weather["is_rain"] else "🟢 Normal Tariff"
            st.caption(f"📡 **CAMPUS WEATHER · HOSUR RD** · {surge_tag}")
            w_c1, w_c2 = st.columns(2)
            w_c1.metric("Temperature", weather["temp"], weather["condition"])
            w_c2.metric("Wind Speed", weather["wind"], "Open-Meteo")


if df.empty:
    st.warning("No records match your sidebar filters. Broaden your selection to restore charts.")
    st.stop()


# ---------------------------------------------------------
# 5. EXECUTIVE KPI METRIC ROW
# ---------------------------------------------------------
total_trips = len(df)
total_riders = int(df["riders_joined"].sum())
avg_savings_pct = round(
    (df["fare_saved_inr"].sum() / df["solo_fare_inr"].sum()) * 100, 1
)
total_saved_inr = int(df["fare_saved_inr"].sum())
total_co2 = round(df["co2_saved_kg"].sum(), 1)
avg_occupancy = round((df["riders_joined"].sum() / df["capacity"].sum()) * 100, 1)
autos_avoided = total_riders - total_trips
sla_gap = round(avg_occupancy - 75.0, 1)

k1, k2, k3, k4 = st.columns(4)
k1.metric(
    label="Total Pooled Trips",
    value=f"{total_trips:,}",
    delta=f"{total_riders:,} Commuters Served",
    border=True,
)
k2.metric(
    label="Avg. Fare Reduction",
    value=f"{avg_savings_pct}%",
    delta=f"₹{total_saved_inr:,} Saved vs Solo",
    border=True,
)
k3.metric(
    label="Vehicle Seat Utilization",
    value=f"{avg_occupancy}%",
    delta=f"{sla_gap:+.1f}% vs 75% SLA",
    border=True,
)
k4.metric(
    label="Total Carbon Offset",
    value=f"{total_co2} kg CO₂",
    delta=f"{autos_avoided:,} Solo Autos Avoided",
    border=True,
)

st.write("")


# ---------------------------------------------------------
# 6. 5-TAB WORKSPACE (4 MATPLOTLIB · 5 ALTAIR · 3 PLOTLY)
# ---------------------------------------------------------
tab_traffic, tab_econ, tab_sustain, tab_demo, tab_ops = st.tabs(
    [
        "🚦 Gate & Rush Telemetry (3)",
        "💰 Fare & Unit Economics (5)",
        "🌿 Corridors & ESG Impact (2)",
        "🎓 Demographics & Safety (2)",
        "🟢 Live Dispatch & Dataset",
    ]
)

# =========================================================
# TAB 1: GATE & RUSH TELEMETRY (EXECUTIVE BRIEFING + PLOTS 1, 2, 3)
# =========================================================
with tab_traffic:
    # Executive Briefing Strip computed dynamically from active filters
    gate_totals = df.groupby("gate")["riders_joined"].sum()
    top_gate = gate_totals.idxmax()
    top_gate_share = round((gate_totals.max() / total_riders) * 100, 1)

    hour_totals = df.groupby("hour")["riders_joined"].sum()
    peak_hour = int(hour_totals.idxmax())
    peak_hour_riders = int(hour_totals.max())

    corridor_savings = df.groupby("destination")["fare_saved_inr"].sum()
    top_corridor = corridor_savings.idxmax()
    top_corridor_saved = int(round(corridor_savings.max()))

    with st.container(border=True):
        b1, b2, b3 = st.columns(3)
        b1.markdown(
            f"**🚪 Primary Exit Bottleneck**  \n"
            f"{top_gate} handles **{top_gate_share}%** of departing riders ({int(gate_totals.max()):,} students)."
        )
        b2.markdown(
            f"**⏰ Peak Campus Rush Window**  \n"
            f"**{peak_hour:02d}:00–{peak_hour + 1:02d}:00** records the highest load (**{peak_hour_riders:,}** pooled riders)."
        )
        b3.markdown(
            f"**💸 Highest-Impact Corridor**  \n"
            f"**{top_corridor}** generated **₹{top_corridor_saved:,}** in cumulative student savings."
        )

    c1, c2 = st.columns([1.4, 1])

    # PLOT 1 (ALTAIR): Interactive Layered Area/Line + Bar with Rich Hover Tooltips
    with c1:
        with st.container(border=True):
            st.subheader("1. Hourly Campus Gate Rush & Ride Demand")
            st.caption("Altair interactive chart · Hover any slot for commuter & vehicle metrics")
            hourly_df = (
                df.groupby("hour")
                .agg(Trips=("trip_id", "count"), Commuters=("riders_joined", "sum"))
                .reset_index()
                .sort_values("hour")
            )
            hourly_df["Time Slot"] = hourly_df["hour"].apply(lambda h: f"{h:02d}:00")
            hourly_df["Avg Riders/Vehicle"] = (
                hourly_df["Commuters"] / hourly_df["Trips"]
            ).round(2)

            tooltips_1 = [
                alt.Tooltip("Time Slot:O", title="Campus Hour"),
                alt.Tooltip("Commuters:Q", title="Total Commuters"),
                alt.Tooltip("Trips:Q", title="Shared Vehicles"),
                alt.Tooltip("Avg Riders/Vehicle:Q", title="Avg Riders/Vehicle", format=".2f"),
            ]

            bars_1 = (
                alt.Chart(hourly_df)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, opacity=0.72, color="#10B981")
                .encode(
                    x=alt.X("Time Slot:O", title="Campus Hour (24h)", sort=None),
                    y=alt.Y("Trips:Q", title="Shared Vehicles (Bars)"),
                    tooltip=tooltips_1,
                )
            )
            area_1 = (
                alt.Chart(hourly_df)
                .mark_area(opacity=0.18, color="#3B82F6")
                .encode(
                    x=alt.X("Time Slot:O", sort=None),
                    y=alt.Y("Commuters:Q", title="Total Commuters (Line)"),
                )
            )
            line_1 = (
                alt.Chart(hourly_df)
                .mark_line(
                    color="#3B82F6",
                    strokeWidth=3,
                    point=alt.OverlayMarkDef(color="#93C5FD", size=70),
                )
                .encode(
                    x=alt.X("Time Slot:O", sort=None),
                    y=alt.Y("Commuters:Q", title="Total Commuters (Line)"),
                    tooltip=tooltips_1,
                )
            )

            chart1 = style_altair_chart(
                alt.layer(bars_1, area_1, line_1).resolve_scale(y="independent"),
                height=325,
            )
            st.altair_chart(chart1, width="stretch")

    # PLOT 2 (MATPLOTLIB): Annotated Horizontal Bar Chart
    with c2:
        with st.container(border=True):
            st.subheader("2. Exit Load by Campus Gate")
            st.caption("Matplotlib chart · Inline passenger & trip volume labels")
            gate_df = (
                df.groupby("gate")
                .agg(Riders=("riders_joined", "sum"), Trips=("trip_id", "count"))
                .reset_index()
                .sort_values("Riders", ascending=True)
            )

            fig2, ax2 = plt.subplots(figsize=(6.2, 4.1), dpi=150)
            apply_mpl_dark_style(fig2, ax2)

            trips_vals = gate_df["Trips"].to_numpy(dtype=float)
            norm_trips = (
                (trips_vals - trips_vals.min()) / (trips_vals.max() - trips_vals.min())
                if trips_vals.max() > trips_vals.min()
                else np.ones_like(trips_vals) * 0.65
            )
            bar_colors = plt.cm.Blues(0.45 + 0.45 * norm_trips)

            bars = ax2.barh(
                gate_df["gate"],
                gate_df["Riders"],
                color=bar_colors,
                height=0.58,
                edgecolor="#93C5FD",
                linewidth=0.6,
            )
            max_riders = max(int(gate_df["Riders"].max()), 1)
            ax2.set_xlim(0, max_riders * 1.32)
            ax2.grid(axis="x", linestyle="--", alpha=0.35, color=MPL_PALETTE["grid"])
            ax2.set_axisbelow(True)
            ax2.set_xlabel("Total Pooled Students", fontsize=9.5)

            for bar, (_, row) in zip(bars, gate_df.iterrows()):
                ax2.text(
                    bar.get_width() + max_riders * 0.025,
                    bar.get_y() + bar.get_height() / 2,
                    f"{int(row['Riders'])} ({int(row['Trips'])} trips)",
                    va="center",
                    ha="left",
                    color=MPL_PALETTE["text"],
                    fontsize=8.5,
                    fontweight="bold",
                )

            fig2.tight_layout()
            render_mpl_chart(fig2)

    # PLOT 3 (MATPLOTLIB): Annotated 2D Congestion Heatmap with Peak Anomaly Stars
    with st.container(border=True):
        st.subheader("3. Weekly Gate Congestion Matrix (Day of Week × Campus Hour)")
        st.caption(
            "Matplotlib heatmap · Cell counts show student volume; ★ marks statistically peak demand cells (> mean + 1.5σ)"
        )
        heat_df = df.groupby(["day_of_week", "hour"])["riders_joined"].sum().reset_index()
        heat_pivot = heat_df.pivot(
            index="hour", columns="day_of_week", values="riders_joined"
        ).fillna(0)
        ordered_cols = [d for d in DAYS_ORDER if d in heat_pivot.columns]
        heat_pivot = heat_pivot[ordered_cols]

        data_mat = heat_pivot.to_numpy(dtype=float)
        mean_val = float(data_mat.mean())
        std_val = float(data_mat.std())
        peak_threshold = mean_val + 1.5 * std_val

        fig3, ax3 = plt.subplots(figsize=(11.5, 4.0), dpi=150)
        apply_mpl_dark_style(fig3, ax3)

        im = ax3.imshow(data_mat, cmap="YlOrRd", aspect="auto")
        ax3.set_xticks(np.arange(len(heat_pivot.columns)))
        ax3.set_xticklabels(heat_pivot.columns, fontsize=9.5)
        ax3.set_yticks(np.arange(len(heat_pivot.index)))
        ax3.set_yticklabels([f"{h:02d}:00" for h in heat_pivot.index], fontsize=9)
        ax3.set_xlabel("Day of Week", fontsize=10)
        ax3.set_ylabel("Campus Hour", fontsize=10)

        # Subtle cell gridlines
        ax3.set_xticks(np.arange(-0.5, len(heat_pivot.columns), 1), minor=True)
        ax3.set_yticks(np.arange(-0.5, len(heat_pivot.index), 1), minor=True)
        ax3.grid(which="minor", color="#0B0F19", linestyle="-", linewidth=1.6)
        ax3.tick_params(which="minor", bottom=False, left=False)

        vmax = max(float(data_mat.max()), 1.0)
        for i in range(data_mat.shape[0]):
            for j in range(data_mat.shape[1]):
                val = int(round(data_mat[i, j]))
                is_peak = std_val > 0 and data_mat[i, j] >= peak_threshold and val > 0
                label = f"{val}★" if is_peak else f"{val}"
                txt_color = "#0F172A" if data_mat[i, j] > vmax * 0.55 else "#F8FAFC"
                ax3.text(
                    j,
                    i,
                    label,
                    ha="center",
                    va="center",
                    color=txt_color,
                    fontsize=8.5,
                    fontweight="bold" if is_peak else "normal",
                )

        cbar = fig3.colorbar(im, ax=ax3, fraction=0.02, pad=0.02)
        cbar.ax.tick_params(colors=MPL_PALETTE["muted"], labelsize=8.5)
        cbar.set_label("Pooled Students", color=MPL_PALETTE["text"], fontsize=9)

        fig3.tight_layout()
        render_mpl_chart(fig3)


# =========================================================
# TAB 2: FARE & UNIT ECONOMICS (PLOTS 4, 5, 6, 11, 12)
# =========================================================
with tab_econ:
    # PLOT 4 (ALTAIR): Grouped Bar Chart with Hover Tooltips
    with st.container(border=True):
        st.subheader("4. Solo Auto/Cab Tariff vs. Pooled Split Fare by Corridor")
        st.caption("Altair grouped bar · Hover bars to inspect average fare and corridor savings %")
        fare_df = (
            df.groupby("destination")
            .agg(
                Solo_Fare=("solo_fare_inr", "mean"),
                Pooled_Fare=("split_fare_inr", "mean"),
            )
            .reset_index()
        )
        fare_df["Savings (%)"] = (
            ((fare_df["Solo_Fare"] - fare_df["Pooled_Fare"]) / fare_df["Solo_Fare"]) * 100
        ).round(1)

        fare_long = fare_df.melt(
            id_vars=["destination", "Savings (%)"],
            value_vars=["Solo_Fare", "Pooled_Fare"],
            var_name="Tariff Type",
            value_name="Fare (₹)",
        )
        fare_long["Tariff Type"] = fare_long["Tariff Type"].replace(
            {
                "Solo_Fare": "Solo Auto/Cab Tariff (₹)",
                "Pooled_Fare": "ChristCommute Split Fare (₹)",
            }
        )

        chart4 = style_altair_chart(
            alt.Chart(fare_long)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("destination:N", title=None, axis=alt.Axis(labelAngle=-14)),
                y=alt.Y("Fare (₹):Q", title="Average Fare (INR ₹)"),
                xOffset="Tariff Type:N",
                color=alt.Color(
                    "Tariff Type:N",
                    scale=alt.Scale(
                        domain=["Solo Auto/Cab Tariff (₹)", "ChristCommute Split Fare (₹)"],
                        range=["#F43F5E", "#10B981"],
                    ),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=[
                    alt.Tooltip("destination:N", title="Corridor"),
                    alt.Tooltip("Tariff Type:N", title="Tariff Mode"),
                    alt.Tooltip("Fare (₹):Q", title="Average Fare (₹)", format=".1f"),
                    alt.Tooltip("Savings (%):Q", title="Corridor Reduction (%)", format=".1f"),
                ],
            ),
            height=330,
        )
        st.altair_chart(chart4, width="stretch")

    e1, e2 = st.columns(2)

    # PLOT 5 (MATPLOTLIB): Box & Whisker + Jittered Scatter with Direct Median Callouts
    with e1:
        with st.container(border=True):
            st.subheader("5. Split Fare Distribution by Vehicle Mode")
            st.caption("Matplotlib boxplot · Direct median fare callouts and trip spread")
            present_vehicles = [v for v in VEHICLES.keys() if v in df["vehicle_type"].values]
            box_data = [df.loc[df["vehicle_type"] == v, "split_fare_inr"].to_numpy() for v in present_vehicles]
            mode_colors = ["#3B82F6", "#06B6D4", "#10B981"][: len(present_vehicles)]

            fig5, ax5 = plt.subplots(figsize=(6.2, 4.2), dpi=150)
            apply_mpl_dark_style(fig5, ax5)

            bp = ax5.boxplot(
                box_data,
                positions=np.arange(1, len(present_vehicles) + 1),
                widths=0.44,
                patch_artist=True,
                showfliers=False,
                medianprops=dict(color="#F8FAFC", linewidth=2.2),
                whiskerprops=dict(color="#94A3B8", linewidth=1.2),
                capprops=dict(color="#94A3B8", linewidth=1.2),
            )
            rng = np.random.default_rng(42)
            for idx, (patch, vals, col) in enumerate(zip(bp["boxes"], box_data, mode_colors), start=1):
                patch.set_facecolor(col)
                patch.set_alpha(0.32)
                patch.set_edgecolor(col)
                patch.set_linewidth(1.6)

                jitter = rng.normal(idx, 0.06, size=len(vals))
                ax5.scatter(jitter, vals, color=col, alpha=0.55, s=16, zorder=3)

                med = float(np.median(vals))
                q75 = float(np.percentile(vals, 75))
                ax5.text(
                    idx,
                    q75 + max(float(df["split_fare_inr"].max()) * 0.04, 4),
                    f"Med: ₹{med:.0f}",
                    ha="center",
                    va="bottom",
                    color=MPL_PALETTE["text"],
                    fontsize=8.5,
                    fontweight="bold",
                )

            ax5.set_xticks(np.arange(1, len(present_vehicles) + 1))
            ax5.set_xticklabels(present_vehicles, fontsize=9.5)
            ax5.set_ylabel("Per-Student Split Fare (₹)", fontsize=9.5)
            ax5.set_ylim(bottom=0, top=float(df["split_fare_inr"].max()) * 1.18)
            ax5.grid(axis="y", linestyle="--", alpha=0.35, color=MPL_PALETTE["grid"])
            ax5.set_axisbelow(True)

            fig5.tight_layout()
            render_mpl_chart(fig5)

    # PLOT 6 (ALTAIR): Interactive Bubble Scatter with Legend Selection & Hover Tooltips
    with e2:
        with st.container(border=True):
            st.subheader("6. Route Distance vs. Student Savings Efficiency")
            st.caption("Altair scatter · Hover bubbles for savings & CO₂; click legend to highlight mode")
            veh_select = alt.selection_point(fields=["vehicle_type"], bind="legend")

            chart6 = style_altair_chart(
                alt.Chart(df)
                .mark_circle(stroke="rgba(255,255,255,0.25)", strokeWidth=0.8)
                .encode(
                    x=alt.X("distance_km:Q", title="Route Distance (km)"),
                    y=alt.Y("fare_saved_inr:Q", title="Saved per Student (₹)"),
                    size=alt.Size(
                        "riders_joined:Q",
                        title="Riders",
                        scale=alt.Scale(range=[55, 360]),
                    ),
                    color=alt.Color(
                        "vehicle_type:N",
                        title="Vehicle",
                        scale=alt.Scale(
                            domain=list(VEHICLES.keys()),
                            range=["#3B82F6", "#06B6D4", "#10B981"],
                        ),
                    ),
                    opacity=alt.condition(veh_select, alt.value(0.85), alt.value(0.15)),
                    tooltip=[
                        alt.Tooltip("trip_id:N", title="Trip ID"),
                        alt.Tooltip("destination:N", title="Corridor"),
                        alt.Tooltip("vehicle_type:N", title="Vehicle"),
                        alt.Tooltip("riders_joined:Q", title="Riders"),
                        alt.Tooltip("distance_km:Q", title="Distance (km)", format=".1f"),
                        alt.Tooltip("split_fare_inr:Q", title="Split Fare (₹)", format=".1f"),
                        alt.Tooltip("fare_saved_inr:Q", title="Saved (₹)", format=".1f"),
                        alt.Tooltip("co2_saved_kg:Q", title="CO₂ Offset (kg)", format=".2f"),
                    ],
                )
                .add_params(veh_select),
                height=330,
            )
            st.altair_chart(chart6, width="stretch")

    # FEATURE 1 (PLOT 11 - PLOTLY): Smart Fare Estimator & Cost Efficiency Gauge
    with st.container(border=True):
        st.subheader("11. Smart Fare Estimator & Cost Efficiency Score")
        st.caption(
            "Simulate per-student split fare, carbon offset, and seat efficiency before publishing a pool"
        )
        est_left, est_right = st.columns([1.25, 1], vertical_alignment="center")

        with est_left:
            ec1, ec2 = st.columns(2)
            est_dest = ec1.selectbox(
                "Destination Corridor",
                options=list(ROUTES.keys()),
                key="est_dest",
            )
            est_veh = ec2.selectbox(
                "Vehicle Mode",
                options=list(VEHICLES.keys()),
                key="est_veh",
            )

            max_cap = VEHICLES[est_veh]
            if "est_riders" not in st.session_state:
                st.session_state["est_riders"] = min(3, max_cap)
            elif st.session_state["est_riders"] > max_cap:
                st.session_state["est_riders"] = max_cap

            ec3, ec4 = st.columns([1.4, 1], vertical_alignment="bottom")
            est_riders = ec3.slider(
                "Expected Riders in Pool",
                min_value=1,
                max_value=max_cap,
                key="est_riders",
            )
            est_rain = ec4.toggle(
                "Rain / Peak Surge (+15%)",
                value=weather["is_rain"],
                key="est_rain_surge",
            )

            est = compute_fare_estimate(est_dest, est_veh, est_riders, est_rain)
            route_hist = df[df["destination"] == est_dest]["split_fare_inr"]
            hist_delta = (
                f"vs ₹{round(route_hist.mean(), 1)} campus avg"
                if not route_hist.empty
                else f"Solo ₹{est['solo_fare']:.0f}"
            )

            em1, em2, em3 = st.columns(3)
            em1.metric(
                "Est. Split Fare",
                f"₹{est['split_fare']}",
                hist_delta,
                border=True,
            )
            em2.metric(
                "Savings vs Solo",
                f"{est['savings_pct']}%",
                f"₹{est['savings_inr']} saved / rider",
                border=True,
            )
            em3.metric(
                "Trip CO₂ Offset",
                f"{est['co2_saved']} kg",
                f"{est['utilization_pct']}% seat fill ({est_riders}/{max_cap})",
                border=True,
            )

        with est_right:
            fig11 = build_efficiency_gauge(est["efficiency_score"])
            st.plotly_chart(fig11, width="stretch")
            st.caption(
                f"Formula: 70% Fare Savings ({est['savings_pct']}%) + 30% Seat Utilization ({est['utilization_pct']}%)"
            )

    # FEATURE 2 (PLOT 12 - PLOTLY): Route Profitability & Pool Conversion Funnel
    with st.container(border=True):
        st.subheader("12. Route Profitability & Pool Conversion Funnel")
        st.caption(
            "Track how initiated campus pools convert into SLA-compliant (≥75% fill) and fully utilized trips"
        )
        fc1, fc2 = st.columns([1, 1.3], vertical_alignment="center")
        available_routes = ["All Corridors"] + sorted(df["destination"].unique().tolist())
        funnel_route = fc1.selectbox(
            "Corridor Scope",
            options=available_routes,
            key="funnel_route_scope",
        )
        funnel_mode = fc2.segmented_control(
            "Funnel Metric",
            options=["Pool Conversion (Trips)", "Seat & Fare Capture"],
            default="Pool Conversion (Trips)",
            key="funnel_mode_select",
        )
        if not funnel_mode:
            funnel_mode = "Pool Conversion (Trips)"

        df_funnel = (
            df if funnel_route == "All Corridors" else df[df["destination"] == funnel_route]
        )
        fig12, f_stats = build_pool_funnel(df_funnel, funnel_mode)

        f_left, f_right = st.columns([1.65, 1], vertical_alignment="center")
        with f_left:
            st.plotly_chart(fig12, width="stretch")
        with f_right:
            fm1, fm2 = st.columns(2)
            fm1.metric(
                "Full-Fill Settlement",
                f"{f_stats['end_to_end_pct']}%",
                "Top-to-bottom conversion",
                border=True,
            )
            fm2.metric(
                "Unfilled Open Seats",
                f"{f_stats['unfilled_seats']:,}",
                "Remaining capacity",
                border=True,
            )
            fm3, fm4 = st.columns(2)
            fm3.metric(
                "Pooled Student Spend",
                f"₹{f_stats['pooled_spend']:,}",
                f"vs ₹{f_stats['solo_potential']:,} solo",
                border=True,
            )
            fm4.metric(
                "Net Corridor Savings",
                f"₹{f_stats['total_student_savings']:,}",
                "Retained by students",
                border=True,
            )


# =========================================================
# TAB 3: CORRIDORS & ESG SUSTAINABILITY (PLOTS 7, 8)
# =========================================================
with tab_sustain:
    s1, s2 = st.columns([1, 1.2])

    # PLOT 7 (PLOTLY): Hierarchical Sunburst Chart
    with s1:
        with st.container(border=True):
            st.subheader("7. Commute Corridor & Vehicle Hierarchy")
            st.caption("Plotly Sunburst · Click any destination slice to drill down into vehicle modes")
            fig7 = px.sunburst(
                df,
                path=["destination", "vehicle_type"],
                values="riders_joined",
                color="fare_saved_inr",
                color_continuous_scale="Tealgrn",
            )
            fig7.update_layout(
                **CHART_THEME,
                height=370,
                coloraxis_colorbar=dict(title="Avg Saved (₹)"),
            )
            st.plotly_chart(fig7, width="stretch")

    # PLOT 8 (ALTAIR): Cumulative Area Trajectory with Hover Tooltips
    with s2:
        with st.container(border=True):
            st.subheader("8. Cumulative Campus Carbon (CO₂) Offset Trajectory")
            st.caption("Altair trajectory · Hover points for daily & cumulative CO₂ savings")
            df_time = df.copy()
            df_time["date"] = pd.to_datetime(df_time["timestamp"]).dt.date
            co2_daily = (
                df_time.groupby("date")["co2_saved_kg"]
                .sum()
                .reset_index()
                .sort_values("date")
            )
            co2_daily["Cumulative_CO2_kg"] = co2_daily["co2_saved_kg"].cumsum().round(2)
            co2_daily["co2_saved_kg"] = co2_daily["co2_saved_kg"].round(2)
            co2_daily["Date Label"] = co2_daily["date"].astype(str)

            area_8 = (
                alt.Chart(co2_daily)
                .mark_area(opacity=0.24, color="#10B981")
                .encode(
                    x=alt.X("Date Label:O", title="Date", sort=None, axis=alt.Axis(labelAngle=-20)),
                    y=alt.Y("Cumulative_CO2_kg:Q", title="Cumulative CO₂ Saved (kg)"),
                )
            )
            line_8 = (
                alt.Chart(co2_daily)
                .mark_line(
                    color="#10B981",
                    strokeWidth=3,
                    point=alt.OverlayMarkDef(color="#34D399", size=75),
                )
                .encode(
                    x=alt.X("Date Label:O", sort=None),
                    y="Cumulative_CO2_kg:Q",
                    tooltip=[
                        alt.Tooltip("Date Label:O", title="Date"),
                        alt.Tooltip("co2_saved_kg:Q", title="Daily CO₂ Saved (kg)", format=".2f"),
                        alt.Tooltip("Cumulative_CO2_kg:Q", title="Cumulative CO₂ (kg)", format=".2f"),
                    ],
                )
            )

            chart8 = style_altair_chart(alt.layer(area_8, line_8), height=370)
            st.altair_chart(chart8, width="stretch")


# =========================================================
# TAB 4: DEMOGRAPHICS & SAFETY (PLOTS 9, 10)
# =========================================================
with tab_demo:
    d1, d2 = st.columns([1, 1.3])

    # PLOT 9 (MATPLOTLIB): Annotated Donut Chart
    with d1:
        with st.container(border=True):
            st.subheader("9. Pool Adoption by Academic Department")
            st.caption("Matplotlib donut · Share of pooled commuters across CHRIST departments")
            dept_df = (
                df.groupby("department")["riders_joined"]
                .sum()
                .reset_index()
                .sort_values("riders_joined", ascending=False)
            )
            dept_colors = ["#3B82F6", "#06B6D4", "#10B981", "#F59E0B", "#EC4899"][
                : len(dept_df)
            ]

            fig9, ax9 = plt.subplots(figsize=(5.6, 4.2), dpi=150)
            fig9.patch.set_alpha(0.0)
            ax9.set_facecolor("none")

            wedges, texts, autotexts = ax9.pie(
                dept_df["riders_joined"],
                labels=dept_df["department"],
                autopct="%1.1f%%",
                pctdistance=0.77,
                labeldistance=1.12,
                startangle=90,
                colors=dept_colors,
                wedgeprops=dict(width=0.42, edgecolor="#111827", linewidth=2.4),
                textprops=dict(color=MPL_PALETTE["text"], fontsize=8.8),
            )
            for autotext in autotexts:
                autotext.set_color("#0F172A")
                autotext.set_fontweight("bold")
                autotext.set_fontsize(8)

            ax9.text(
                0,
                0.05,
                f"{int(dept_df['riders_joined'].sum()):,}",
                ha="center",
                va="center",
                color=MPL_PALETTE["text"],
                fontsize=15,
                fontweight="bold",
            )
            ax9.text(
                0,
                -0.14,
                "Total Riders",
                ha="center",
                va="center",
                color=MPL_PALETTE["muted"],
                fontsize=8.5,
            )
            ax9.axis("equal")

            fig9.tight_layout()
            render_mpl_chart(fig9)

    # PLOT 10 (ALTAIR): 100% Normalized Stacked Bar with Hover Tooltips
    with d2:
        with st.container(border=True):
            st.subheader("10. Safety Pool Preference Share by Hour (%)")
            st.caption("Altair stacked bar · Hover segments to inspect hourly safety split")
            safety_df = (
                df.groupby(["hour", "pool_type"])["trip_id"]
                .count()
                .reset_index()
                .rename(columns={"trip_id": "Trips"})
            )
            hourly_totals = safety_df.groupby("hour")["Trips"].transform("sum")
            safety_df["Share (%)"] = safety_df["Trips"].div(hourly_totals).mul(100).round(1)
            safety_df["Time Slot"] = safety_df["hour"].apply(lambda h: f"{h:02d}:00")

            chart10 = style_altair_chart(
                alt.Chart(safety_df)
                .mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
                .encode(
                    x=alt.X("Time Slot:O", title="Campus Hour (24h)", sort=None),
                    y=alt.Y(
                        "Share (%):Q",
                        title="Share of Pools (%)",
                        scale=alt.Scale(domain=[0, 100]),
                    ),
                    color=alt.Color(
                        "pool_type:N",
                        title="Safety Tag",
                        scale=alt.Scale(
                            domain=["Open to All", "Female Only", "Male Only"],
                            range=["#3B82F6", "#EC4899", "#10B981"],
                        ),
                        legend=alt.Legend(orient="top", title=None),
                    ),
                    tooltip=[
                        alt.Tooltip("Time Slot:O", title="Campus Hour"),
                        alt.Tooltip("pool_type:N", title="Safety Tag"),
                        alt.Tooltip("Trips:Q", title="Pools"),
                        alt.Tooltip("Share (%):Q", title="Hourly Share (%)", format=".1f"),
                    ],
                ),
                height=350,
            )
            st.altair_chart(chart10, width="stretch")


# =========================================================
# TAB 5: LIVE DISPATCH OPERATIONS & DATASET EXPLORER
# =========================================================
with tab_ops:
    op1, op2 = st.columns([1.45, 1])

    with op1:
        st.subheader("🟢 Live Active Ride Pools (Book Seat)")
        active_pools = df[df["open_seats"] > 0].tail(6)
        if active_pools.empty:
            st.info("No open seats match your active filter. Dispatch a new pool on the right!")
        else:
            card_cols = st.columns(2)
            for idx, (_, row) in enumerate(active_pools.iterrows()):
                with card_cols[idx % 2]:
                    with st.container(border=True):
                        r_top1, r_top2 = st.columns([2, 1])
                        r_top1.markdown(f"**{row['trip_id']} · {row['destination']}**")
                        r_top2.caption(f"`{row['pool_type']}`")
                        st.caption(f"📍 {row['gate']} · 🚘 {row['vehicle_type']}")

                        m_a, m_b = st.columns(2)
                        m_a.metric(
                            "Split Fare",
                            f"₹{row['split_fare_inr']}",
                            f"Save ₹{row['fare_saved_inr']}",
                        )
                        m_b.metric(
                            "Seats Open",
                            f"{int(row['open_seats'])} / {int(row['capacity'])}",
                            "Available",
                        )

                        if st.button(
                            f"Join {row['trip_id']} (+1 Seat)",
                            key=f"join_{row['trip_id']}",
                            width="stretch",
                        ):
                            mask = df_raw["trip_id"] == row["trip_id"]
                            df_raw.loc[mask, "riders_joined"] += 1
                            df_raw.loc[mask, "open_seats"] -= 1
                            new_riders = int(df_raw.loc[mask, "riders_joined"].values[0])
                            solo = float(row["solo_fare_inr"])
                            new_split = round(solo / new_riders, 1)
                            df_raw.loc[mask, "split_fare_inr"] = new_split
                            df_raw.loc[mask, "fare_saved_inr"] = round(
                                solo - new_split, 1
                            )
                            df_raw.to_csv(DATASET_PATH, index=False)
                            st.toast(
                                f"Joined {row['trip_id']}! All 12 charts updated.",
                                icon="✅",
                            )
                            st.rerun()

    with op2:
        st.subheader("➕ Publish New Campus Pool")
        with st.form("new_trip_form", clear_on_submit=True):
            f_gate = st.selectbox("Pickup Campus Gate", CAMPUS_GATES)
            f_dest = st.selectbox("Destination Corridor", list(ROUTES.keys()))
            f_veh = st.selectbox("Vehicle Mode", list(VEHICLES.keys()))
            f_dept = st.selectbox("Department", DEPARTMENTS)
            f_pool = st.selectbox(
                "Safety Category", ["Open to All", "Female Only", "Male Only"]
            )
            f_riders = st.number_input(
                "Initial Riders (incl. Host)", min_value=1, max_value=3, value=1
            )

            if st.form_submit_button("Publish Trip to Dataset", width="stretch"):
                now = datetime.now()
                cap = VEHICLES[f_veh]
                solo = ROUTES[f_dest]["solo_fare"]
                dist = ROUTES[f_dest]["dist_km"]
                split = round(solo / f_riders, 1)
                new_row = pd.DataFrame(
                    [
                        {
                            "trip_id": f"CC-{1001 + len(df_raw)}",
                            "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
                            "day_of_week": now.strftime("%A"),
                            "hour": now.hour,
                            "gate": f_gate,
                            "destination": f_dest,
                            "department": f_dept,
                            "vehicle_type": f_veh,
                            "capacity": cap,
                            "riders_joined": f_riders,
                            "open_seats": cap - f_riders,
                            "solo_fare_inr": solo,
                            "split_fare_inr": split,
                            "fare_saved_inr": round(solo - split, 1),
                            "distance_km": dist,
                            "co2_saved_kg": round((f_riders - 1) * dist * 0.19, 2),
                            "pool_type": f_pool,
                            "status": "Active",
                        }
                    ]
                )
                pd.concat([df_raw, new_row], ignore_index=True).to_csv(
                    DATASET_PATH, index=False
                )
                st.success("Trip published! All KPIs and 12 charts refreshed.")
                st.rerun()

    st.divider()
    st.subheader(
        f"🗂️ Enterprise Dataset Explorer ({len(df)} of {len(df_raw)} records)"
    )
    st.dataframe(
        df.sort_values("timestamp", ascending=False),
        width="stretch",
        hide_index=True,
        column_config={
            "solo_fare_inr": st.column_config.NumberColumn("Solo Fare", format="₹%.0f"),
            "split_fare_inr": st.column_config.NumberColumn("Split Fare", format="₹%.1f"),
            "fare_saved_inr": st.column_config.NumberColumn("Saved", format="₹%.1f"),
            "distance_km": st.column_config.NumberColumn("Distance", format="%.1f km"),
            "co2_saved_kg": st.column_config.ProgressColumn(
                "CO₂ Offset (kg)", min_value=0, max_value=12, format="%.2f kg"
            ),
        },
    )
