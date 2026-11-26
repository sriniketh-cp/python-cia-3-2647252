# 🎓 ChristCommute Pool — Campus Mobility Intelligence Dashboard

An interactive Python & Streamlit analytics dashboard built for **CHRIST (Deemed to be University), Bengaluru** to monitor campus gate congestion, ride-pooling unit economics, ESG carbon offsets, commuter safety preferences, and live ride-pool dispatch.

---

## ✨ Key Features

- **Executive Telemetry Header & Live Campus Weather:** Integrates Open-Meteo atmospheric telemetry for Hosur Road (`12.9345° N, 77.6060° E`) with automatic rain-surge detection and a graceful offline fallback.
- **Interactive Mobility Slicers:** Filter in real time by Campus Gate, Day of Week, Campus Hour Window (`08:00–18:00`), Academic Department, Pool Safety Category, Split Fare Cap, and Open-Seat Availability.
- **Balanced Multi-Library Visualization Stack (12 Visuals):**
  - **Matplotlib (4):** Exit Load by Campus Gate, Weekly Gate Congestion Matrix (with `★` anomaly markers), Split Fare Distribution by Vehicle Mode (boxplot + jittered scatter), and Pool Adoption by Academic Department (annotated donut).
  - **Altair (5):** Hourly Campus Gate Rush & Ride Demand, Solo vs. Pooled Split Fare Comparison, Route Distance vs. Student Savings Efficiency (interactive legend & tooltips), Cumulative Campus Carbon (CO₂) Offset Trajectory, and Safety Pool Preference Share by Hour.
  - **Plotly (3):** Commute Corridor & Vehicle Hierarchy Sunburst, Smart Fare Estimator & Cost Efficiency Gauge, and Route Profitability & Pool Conversion Funnel.
- **Smart Fare Estimator:** Calculates per-rider split fares, savings vs. solo rides, rain-surge adjustments, CO₂ offsets, and a live Cost Efficiency Gauge.
- **Live Dispatch & Dataset Management:** Join active pools with open seats, publish new campus pools, upload custom CSV datasets, or download the active dataset.

---

## 📊 Dashboard Structure (5 Tabs)

| Tab | Focus | Included Visuals / Modules |
|---|---|---|
| **Gate & Rush Telemetry** | Peak hours & exit bottlenecks | Hourly Gate Rush (Altair), Exit Load by Gate (Matplotlib), Weekly Congestion Matrix (Matplotlib) |
| **Fare & Unit Economics** | Cost savings & conversion | Solo vs. Pooled Fare (Altair), Split Fare Distribution (Matplotlib), Distance vs. Savings (Altair), Smart Fare Estimator & Gauge (Plotly), Pool Conversion Funnel (Plotly) |
| **Corridors & ESG Impact** | Route hierarchy & CO₂ offset | Corridor & Vehicle Sunburst (Plotly), Cumulative CO₂ Offset Trajectory (Altair) |
| **Demographics & Safety** | Adoption & safety pools | Department Adoption Donut (Matplotlib), Hourly Safety Pool Share (Altair) |
| **Live Dispatch & Dataset** | Operations & data I/O | Active Ride Pools (book seat), Publish New Campus Pool, Dataset Preview |

---

## 🗂️ Project Structure

```text
.
├── app.py                         # Main Streamlit application
├── christ_commute_dataset.csv     # 18-column campus commute dataset (auto-generated if missing)
├── christ_university_image.jpg    # University crest/wordmark used in header & sidebar
├── requirements.txt               # Python dependencies
├── .gitignore                     # Git ignore rules
└── .streamlit/
    └── config.toml                # Dark theme & branding configuration
```

---

## 🚀 Getting Started Locally

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd <your-repo-folder>
```

### 2. Create a virtual environment & install dependencies
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Run the Streamlit app
```bash
streamlit run app.py
```

---

## ☁️ Deploying to Streamlit Community Cloud

1. Push all project files (`app.py`, `requirements.txt`, `.gitignore`, `.streamlit/config.toml`, `christ_commute_dataset.csv`, and `christ_university_image.jpg`) to a GitHub repository.
2. Open [share.streamlit.io](https://share.streamlit.io) and click **New app**.
3. Select your repository, branch, and set **Main file path** to `app.py`.
4. Click **Deploy**.

> **Note on Persistence:** Trip additions and seat bookings update `christ_commute_dataset.csv` on the local filesystem. On stateless hosts like Streamlit Community Cloud, these updates persist during the active container session and reset to the repository's committed CSV on redeploy or reboot.

---

## 🛠️ Tech Stack

- **Framework:** Python, Streamlit
- **Visualization:** Matplotlib, Altair, Plotly
- **Data & Image Processing:** Pandas, NumPy, Pillow, Requests
