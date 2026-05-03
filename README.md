# 🏭 Plant Location Optimization — Ashok Leyland

> A dynamic, data-driven web application for strategic plant site selection using Multi-Criteria Decision Making (MCDM), AHP-style weight analysis, and Monte Carlo simulation.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python)
![Flask](https://img.shields.io/badge/Flask-3.x-black?logo=flask)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

---

## 📌 Overview

This tool helps operations research and strategy teams evaluate and rank candidate plant locations across India based on six key criteria:

| Criterion | Description |
|---|---|
| **Vendor Base** | Auto component cluster density, ACMA members, Tier-1/2 suppliers |
| **Manpower** | Skilled labour availability, ITI/engineering colleges, wage rates |
| **CAPEX** | Land cost, construction index, power/water connection capex |
| **Govt / Tax SOPs** | Capital subsidies, SGST exemptions, single-window approvals |
| **Logistics Cost** | Port distance, freight rates, DFC access, road/rail connectivity |
| **Economies of Scale** | Cluster maturity, existing OEM presence, supplier park availability |

The system processes **28 candidate locations** across South, West, and North India and outputs a ranked decision model with risk analysis.

---

## 🚀 Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/plant-location-optimizer.git
cd plant-location-optimizer
```

### 2. Set up virtual environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r backend/requirements.txt
```

### 4. Run the application
```bash
cd backend
python app.py
```

### 5. Open in browser
```
http://127.0.0.1:5000
```

---

## 📁 Project Structure

```
plant-location-optimizer/
├── README.md                    ← This file
├── .gitignore                   ← Git configuration
├── Procfile                     ← Railway deployment config
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
│
├── backend/
│   ├── app.py                   ← Flask server & optimization engine
│   ├── requirements.txt         ← Python dependencies
│   ├── README.md
│   ├── uploads/                 ← User uploads (gitignored)
│   └── data/
│       ├── Ashok_Leyland.xlsx
│       └── Ashok_Leyland_Normalized_Dataset.xlsx
│
└── frontend/
    ├── README.md
    ├── templates/
    │   └── index.html           ← Web dashboard
    └── static/
        ├── app.js               ← Frontend logic
        └── style.css            ← Styling
```

---

## 📊 Features

### Dashboard
- **Top 5 Recommendations** — Ranked cards with risk levels
- **Bar Chart** — All 28 locations ranked by score
- **Radar Chart** — Top 3 locations across criteria
- **Scatter Plot** — Score vs Risk analysis
- **Scenario Comparison** — Base vs Cost-Optimized vs Growth-Focused
- **Full Rankings Table** — Sortable, filterable

### Optimization Engine
- **Custom Weights** — Adjust 6 criteria with auto-balancing
- **Constraint Filters** — Set minimum thresholds
- **Scenarios** — Base Case, Cost-Optimized, Growth-Focused
- **Monte Carlo Simulation** — 1,000 iterations with risk classification
- **Export** — Excel (4 sheets) or PDF

### Data Management
- **Default Dataset** — 28 Ashok Leyland locations (India)
- **Custom Upload** — Excel/CSV with any location data
- **Normalization** — Automatic 0-100 score scaling

---

## 🔬 How It Works

### Weighted Composite Score
```
Score = Σ (weight_i / 100) × normalized_score_i
```

### Monte Carlo Simulation
- **1,000 iterations** with ±10% weight perturbation
- **Risk Levels**: Low (CV<3%), Medium (CV<6%), High (CV≥6%)
- **Confidence Intervals**: 5th–95th percentile bounds

### Scenario Weight Modifiers
| Criterion | Base | Cost-Optimized | Growth-Focused |
|---|---|---|---|
| Vendor Base | 1.0× | 0.8× | 1.4× |
| Manpower | 1.0× | 0.9× | 1.2× |
| CAPEX | 1.0× | 1.5× | 0.7× |
| Govt/Tax | 1.0× | 1.2× | 0.9× |
| Logistics | 1.0× | 1.5× | 0.8× |
| Economies of Scale | 1.0× | 0.8× | 1.5× |

---

## 🛠️ Tech Stack

- **Backend**: Python 3.9+, Flask 3.x
- **Optimization**: NumPy, SciPy, Pandas
- **Excel I/O**: openpyxl
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Charts**: Chart.js 4.x
- **Deployment**: Gunicorn + Railway

---

## 🚢 Deployment

### Railway (Recommended - Free)
```bash
git push -u origin main
```
Then:
1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub
3. New Project → Deploy from GitHub repo
4. Select this repository
5. Auto-deploys on each push

---

## 📋 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Serve dashboard |
| GET | `/api/default-data` | Get 28-location dataset (JSON) |
| POST | `/upload` | Upload custom Excel/CSV |
| POST | `/optimize` | Run optimization pipeline |
| POST | `/export-custom` | Download Excel report |

---

## 📄 License

MIT License — See [LICENSE](./LICENSE) file

---

## 🤝 Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines.

---

**Made with ❤️ for strategic decision-making in plant location selection**
