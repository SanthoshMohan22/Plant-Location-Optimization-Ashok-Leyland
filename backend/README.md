# Backend — Plant Location Optimizer

Flask-based Python optimization engine.

## Structure

```
backend/
├── app.py              ← Flask server + full optimization pipeline
├── requirements.txt    ← Python dependencies
├── uploads/            ← Uploaded files land here (gitignored)
└── data/
    ├── Ashok_Leyland.xlsx                    ← Raw 55-column dataset
    └── Ashok_Leyland_Normalized_Dataset.xlsx ← Min-max normalized scores (0–100)
```

## Running

```bash
pip install -r requirements.txt
python app.py
```

Server starts at `http://127.0.0.1:5000`

## Key Functions in `app.py`

| Function | Description |
|---|---|
| `load_default_data()` | Reads normalized Excel dataset |
| `apply_scenario_weights()` | Applies scenario multipliers and renormalizes |
| `apply_constraints()` | Marks locations as feasible/infeasible |
| `calculate_composite_score()` | Weighted sum of criteria scores |
| `run_monte_carlo()` | 1000-iteration weight perturbation simulation |
| `classify_risk()` | Low / Medium / High based on coefficient of variation |
| `run_optimization()` | Full pipeline — returns ranked results |
| `build_excel_report()` | Generates 4-sheet formatted Excel workbook |

## API Endpoints

| Method | Route | Description |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/api/default-data` | Default dataset JSON |
| POST | `/upload` | Upload custom dataset |
| POST | `/optimize` | Run optimization |
| POST | `/export-custom` | Download Excel report |
