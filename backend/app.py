import os
import json
import io
import numpy as np
import pandas as pd
from flask import Flask, request, jsonify, render_template, send_file, session
from werkzeug.utils import secure_filename
import openpyxl
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side, GradientFill
)
from openpyxl.chart import BarChart, Reference
from openpyxl.utils import get_column_letter

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR  = os.path.join(BASE_DIR, "..", "frontend")

app = Flask(
    __name__,
    template_folder=os.path.join(FRONTEND_DIR, "templates"),
    static_folder=os.path.join(FRONTEND_DIR, "static"),
)
app.secret_key = "ashok_leyland_optimizer_2024"
app.config["UPLOAD_FOLDER"] = os.path.join(BASE_DIR, "uploads")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

DEFAULT_DATA_FILE = os.path.join(BASE_DIR, "data", "Ashok_Leyland_Normalized_Dataset.xlsx")

CRITERIA = ["vendor_base", "manpower", "capex", "govt_tax", "logistics", "economies_scale"]
CRITERIA_LABELS = {
    "vendor_base": "Vendor Base Score",
    "manpower": "Manpower",
    "capex": "CAPEX",
    "govt_tax": "Govt/Tax SOPs",
    "logistics": "Logistics Cost",
    "economies_scale": "Economies of Scale",
}

SCENARIO_WEIGHT_MODIFIERS = {
    "base": {
        "vendor_base": 1.0, "manpower": 1.0, "capex": 1.0,
        "govt_tax": 1.0, "logistics": 1.0, "economies_scale": 1.0
    },
    "cost_optimized": {
        "vendor_base": 0.8, "manpower": 0.9, "capex": 1.5,
        "govt_tax": 1.2, "logistics": 1.5, "economies_scale": 0.8
    },
    "growth_focused": {
        "vendor_base": 1.4, "manpower": 1.2, "capex": 0.7,
        "govt_tax": 0.9, "logistics": 0.8, "economies_scale": 1.5
    },
}


def load_default_data():
    """Load the default normalized dataset from Excel."""
    wb = openpyxl.load_workbook(DEFAULT_DATA_FILE)
    ws = wb["Normalized Dataset"]
    locations = []
    for row in ws.iter_rows(min_row=4, max_row=31, values_only=True):
        if row[0] is None or row[2] is None:
            continue
        try:
            loc = {
                "region": str(row[0]).strip() if row[0] else "",
                "state": str(row[1]).strip() if row[1] else "",
                "location": str(row[2]).strip() if row[2] else "",
                "vendor_base": float(row[3]) if row[3] is not None else 0.0,
                "manpower": float(row[4]) if row[4] is not None else 0.0,
                "capex": float(row[5]) if row[5] is not None else 0.0,
                "govt_tax": float(row[6]) if row[6] is not None else 0.0,
                "logistics": float(row[7]) if row[7] is not None else 0.0,
                "economies_scale": float(row[8]) if row[8] is not None else 0.0,
            }
            locations.append(loc)
        except (TypeError, ValueError):
            continue
    return locations


def apply_scenario_weights(weights, scenario):
    """Apply scenario modifiers to weights and renormalize to 100."""
    modifiers = SCENARIO_WEIGHT_MODIFIERS.get(scenario, SCENARIO_WEIGHT_MODIFIERS["base"])
    modified = {k: weights[k] * modifiers[k] for k in CRITERIA}
    total = sum(modified.values())
    if total == 0:
        total = 1
    normalized = {k: (v / total) * 100 for k, v in modified.items()}
    return normalized


def apply_constraints(locations, constraints):
    """Filter locations that don't meet minimum threshold constraints."""
    feasible = []
    for loc in locations:
        ok = True
        for crit in CRITERIA:
            min_key = f"{crit}_min"
            min_val = constraints.get(min_key, 0)
            if loc.get(crit, 0) < min_val:
                ok = False
                break
        loc_copy = dict(loc)
        loc_copy["feasible"] = ok
        feasible.append(loc_copy)
    return feasible


def calculate_composite_score(loc, weights_pct):
    """Calculate weighted composite score (0-100)."""
    total_weight = sum(weights_pct.values())
    if total_weight == 0:
        return 0.0
    score = 0.0
    for crit in CRITERIA:
        w = weights_pct.get(crit, 0) / 100.0
        score += w * loc.get(crit, 0)
    return round(score, 4)


def run_monte_carlo(loc, weights_pct, n_iterations=1000, perturbation=0.10):
    """
    Run Monte Carlo simulation with ±perturbation on weights.
    Returns mean, std, ci_lower (5th pct), ci_upper (95th pct).
    """
    rng = np.random.default_rng(seed=42)
    scores = []
    weight_array = np.array([weights_pct.get(c, 0) for c in CRITERIA], dtype=float)
    criteria_values = np.array([loc.get(c, 0) for c in CRITERIA], dtype=float)

    for _ in range(n_iterations):
        noise = rng.uniform(1 - perturbation, 1 + perturbation, size=len(CRITERIA))
        perturbed = weight_array * noise
        perturbed_sum = perturbed.sum()
        if perturbed_sum == 0:
            perturbed_sum = 1
        perturbed_norm = (perturbed / perturbed_sum) * 100
        score = np.dot(perturbed_norm / 100.0, criteria_values)
        scores.append(score)

    scores_arr = np.array(scores)
    mean = float(np.mean(scores_arr))
    std = float(np.std(scores_arr))
    ci_lower = float(np.percentile(scores_arr, 5))
    ci_upper = float(np.percentile(scores_arr, 95))
    return mean, std, ci_lower, ci_upper


def classify_risk(std, composite_score):
    """Classify risk level based on Monte Carlo std deviation."""
    cv = (std / composite_score * 100) if composite_score > 0 else 0
    if cv < 3:
        return "Low"
    elif cv < 6:
        return "Medium"
    else:
        return "High"


def run_optimization(data, weights, constraints, scenario):
    """Full optimization pipeline."""
    # Apply scenario weight modifiers
    scenario_weights = apply_scenario_weights(weights, scenario)

    # Apply constraints
    locations_with_feasibility = apply_constraints(data, constraints)

    results = []
    for loc in locations_with_feasibility:
        composite = calculate_composite_score(loc, scenario_weights)
        mc_mean, mc_std, ci_lower, ci_upper = run_monte_carlo(loc, scenario_weights)
        risk = classify_risk(mc_std, composite if composite > 0 else 1)

        result = {
            "location": loc["location"],
            "state": loc["state"],
            "region": loc["region"],
            "vendor_base": round(loc["vendor_base"], 2),
            "manpower": round(loc["manpower"], 2),
            "capex": round(loc["capex"], 2),
            "govt_tax": round(loc["govt_tax"], 2),
            "logistics": round(loc["logistics"], 2),
            "economies_scale": round(loc["economies_scale"], 2),
            "composite_score": round(composite, 2),
            "monte_carlo_mean": round(mc_mean, 2),
            "monte_carlo_std": round(mc_std, 2),
            "ci_lower": round(ci_lower, 2),
            "ci_upper": round(ci_upper, 2),
            "risk_level": risk,
            "feasible": loc["feasible"],
        }
        results.append(result)

    # Sort by composite score descending
    results.sort(key=lambda x: x["composite_score"], reverse=True)

    # Assign ranks
    for i, r in enumerate(results):
        r["rank"] = i + 1

    feasible_count = sum(1 for r in results if r["feasible"])
    return results, feasible_count


def build_excel_report(rankings, scenario, weights):
    """Build a formatted Excel workbook and return as BytesIO."""
    wb = openpyxl.Workbook()

    # ── Color palette ──────────────────────────────────────────────────────────
    NAVY = "1B2A4A"
    ORANGE = "E8611A"
    LIGHT_ORANGE = "FFF0E6"
    LIGHT_BLUE = "EBF0FA"
    WHITE = "FFFFFF"
    DARK_GRAY = "4A4A4A"
    MID_GRAY = "D0D0D0"

    header_font = Font(name="Calibri", bold=True, color=WHITE, size=11)
    title_font = Font(name="Calibri", bold=True, color=WHITE, size=14)
    sub_font = Font(name="Calibri", bold=True, color=NAVY, size=11)
    body_font = Font(name="Calibri", size=10)
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left = Alignment(horizontal="left", vertical="center")

    navy_fill = PatternFill("solid", fgColor=NAVY)
    orange_fill = PatternFill("solid", fgColor=ORANGE)
    light_orange_fill = PatternFill("solid", fgColor=LIGHT_ORANGE)
    light_blue_fill = PatternFill("solid", fgColor=LIGHT_BLUE)
    alt_fill = PatternFill("solid", fgColor="F5F8FF")

    thin = Side(style="thin", color=MID_GRAY)
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    def set_col_widths(ws, widths):
        for col_letter, width in widths.items():
            ws.column_dimensions[col_letter].width = width

    def write_header_row(ws, row_num, headers, fill=None):
        fill = fill or navy_fill
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=row_num, column=col, value=h)
            cell.font = header_font
            cell.fill = fill
            cell.alignment = center
            cell.border = border

    # ── Sheet 1: Summary Dashboard ─────────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "Summary Dashboard"
    ws1.sheet_view.showGridLines = False

    # Title block
    ws1.merge_cells("A1:J1")
    t = ws1["A1"]
    t.value = "PLANT LOCATION OPTIMIZATION — ASHOK LEYLAND"
    t.font = Font(name="Calibri", bold=True, color=WHITE, size=16)
    t.fill = navy_fill
    t.alignment = center
    ws1.row_dimensions[1].height = 36

    ws1.merge_cells("A2:J2")
    s = ws1["A2"]
    s.value = f"Scenario: {scenario.replace('_', ' ').title()}  |  Generated by Plant Location Optimizer"
    s.font = Font(name="Calibri", bold=False, color=WHITE, size=10)
    s.fill = PatternFill("solid", fgColor=DARK_GRAY)
    s.alignment = center
    ws1.row_dimensions[2].height = 20

    # Weights summary
    ws1.merge_cells("A4:J4")
    ws1["A4"].value = "Applied Weights"
    ws1["A4"].font = Font(name="Calibri", bold=True, color=NAVY, size=12)
    ws1["A4"].alignment = left

    weight_headers = [CRITERIA_LABELS[c] for c in CRITERIA]
    write_header_row(ws1, 5, weight_headers, fill=PatternFill("solid", fgColor=ORANGE))
    for col, crit in enumerate(CRITERIA, 1):
        cell = ws1.cell(row=6, column=col, value=f"{weights.get(crit, 0):.1f}%")
        cell.font = sub_font
        cell.alignment = center
        cell.fill = light_orange_fill
        cell.border = border

    # Top 5 header
    ws1.merge_cells("A8:J8")
    ws1["A8"].value = "TOP 5 RECOMMENDED LOCATIONS"
    ws1["A8"].font = Font(name="Calibri", bold=True, color=WHITE, size=12)
    ws1["A8"].fill = orange_fill
    ws1["A8"].alignment = center
    ws1.row_dimensions[8].height = 24

    top5_headers = ["Rank", "Location", "State", "Region",
                    "Composite Score", "Vendor Base", "Manpower", "CAPEX",
                    "Govt/Tax", "Logistics", "Economies of Scale",
                    "MC Mean", "MC Std", "CI Lower", "CI Upper", "Risk Level"]
    # Trim to 10 cols for sheet width
    top5_headers_short = ["Rank", "Location", "State", "Region",
                          "Composite Score", "MC Mean", "CI Lower", "CI Upper",
                          "Risk Level", "Feasible"]
    write_header_row(ws1, 9, top5_headers_short)

    top5 = [r for r in rankings if r["feasible"]][:5]
    for i, r in enumerate(top5):
        row_num = 10 + i
        fill = light_orange_fill if i % 2 == 0 else light_blue_fill
        vals = [r["rank"], r["location"], r["state"], r["region"],
                r["composite_score"], r["monte_carlo_mean"],
                r["ci_lower"], r["ci_upper"], r["risk_level"],
                "Yes" if r["feasible"] else "No"]
        for col, v in enumerate(vals, 1):
            cell = ws1.cell(row=row_num, column=col, value=v)
            cell.font = body_font
            cell.alignment = center
            cell.fill = fill
            cell.border = border
        ws1.row_dimensions[row_num].height = 18

    set_col_widths(ws1, {
        "A": 6, "B": 22, "C": 16, "D": 10,
        "E": 16, "F": 12, "G": 12, "H": 12,
        "I": 12, "J": 10
    })

    # ── Sheet 2: Full Rankings ─────────────────────────────────────────────────
    ws2 = wb.create_sheet("Full Rankings")
    ws2.sheet_view.showGridLines = False

    ws2.merge_cells("A1:P1")
    ws2["A1"].value = "FULL LOCATION RANKINGS"
    ws2["A1"].font = title_font
    ws2["A1"].fill = navy_fill
    ws2["A1"].alignment = center
    ws2.row_dimensions[1].height = 30

    full_headers = ["Rank", "Location", "State", "Region",
                    "Vendor Base", "Manpower", "CAPEX", "Govt/Tax",
                    "Logistics", "Economies of Scale", "Composite Score",
                    "MC Mean", "MC Std", "CI Lower", "CI Upper", "Risk Level", "Feasible"]
    write_header_row(ws2, 2, full_headers)

    for i, r in enumerate(rankings):
        row_num = 3 + i
        fill = alt_fill if i % 2 == 0 else PatternFill("solid", fgColor=WHITE)
        vals = [r["rank"], r["location"], r["state"], r["region"],
                r["vendor_base"], r["manpower"], r["capex"], r["govt_tax"],
                r["logistics"], r["economies_scale"], r["composite_score"],
                r["monte_carlo_mean"], r["monte_carlo_std"],
                r["ci_lower"], r["ci_upper"], r["risk_level"],
                "Yes" if r["feasible"] else "No"]
        for col, v in enumerate(vals, 1):
            cell = ws2.cell(row=row_num, column=col, value=v)
            cell.font = body_font
            cell.alignment = center
            cell.fill = fill
            cell.border = border
        ws2.row_dimensions[row_num].height = 16

    set_col_widths(ws2, {
        "A": 6, "B": 22, "C": 16, "D": 10,
        "E": 13, "F": 13, "G": 13, "H": 13,
        "I": 13, "J": 16, "K": 16, "L": 12,
        "M": 10, "N": 10, "O": 10, "P": 12, "Q": 10
    })

    # ── Sheet 3: Scenario Comparison ───────────────────────────────────────────
    ws3 = wb.create_sheet("Scenario Comparison")
    ws3.sheet_view.showGridLines = False

    ws3.merge_cells("A1:G1")
    ws3["A1"].value = "SCENARIO COMPARISON"
    ws3["A1"].font = title_font
    ws3["A1"].fill = navy_fill
    ws3["A1"].alignment = center
    ws3.row_dimensions[1].height = 30

    scenario_headers = ["Location", "State",
                        "Base Case Score", "Cost-Optimized Score",
                        "Growth-Focused Score", "Best Scenario", "Rank (Current)"]
    write_header_row(ws3, 2, scenario_headers)

    # Compute scores for all 3 scenarios
    default_data = load_default_data()
    scenario_results = {}
    for sc in ["base", "cost_optimized", "growth_focused"]:
        sc_weights = apply_scenario_weights(weights, sc)
        sc_scores = {}
        for loc in default_data:
            sc_scores[loc["location"]] = round(calculate_composite_score(loc, sc_weights), 2)
        scenario_results[sc] = sc_scores

    for i, r in enumerate(rankings):
        row_num = 3 + i
        fill = alt_fill if i % 2 == 0 else PatternFill("solid", fgColor=WHITE)
        base_s = scenario_results["base"].get(r["location"], 0)
        cost_s = scenario_results["cost_optimized"].get(r["location"], 0)
        growth_s = scenario_results["growth_focused"].get(r["location"], 0)
        best = max(
            [("Base Case", base_s), ("Cost-Optimized", cost_s), ("Growth-Focused", growth_s)],
            key=lambda x: x[1]
        )[0]
        vals = [r["location"], r["state"], base_s, cost_s, growth_s, best, r["rank"]]
        for col, v in enumerate(vals, 1):
            cell = ws3.cell(row=row_num, column=col, value=v)
            cell.font = body_font
            cell.alignment = center
            cell.fill = fill
            cell.border = border
        ws3.row_dimensions[row_num].height = 16

    set_col_widths(ws3, {
        "A": 22, "B": 16, "C": 18, "D": 20, "E": 18, "F": 16, "G": 14
    })

    # ── Sheet 4: Monte Carlo Results ───────────────────────────────────────────
    ws4 = wb.create_sheet("Monte Carlo Results")
    ws4.sheet_view.showGridLines = False

    ws4.merge_cells("A1:H1")
    ws4["A1"].value = "MONTE CARLO SIMULATION RESULTS (1000 Iterations, ±10% Weight Perturbation)"
    ws4["A1"].font = title_font
    ws4["A1"].fill = navy_fill
    ws4["A1"].alignment = center
    ws4.row_dimensions[1].height = 30

    mc_headers = ["Rank", "Location", "State",
                  "Composite Score", "MC Mean", "MC Std Dev",
                  "CI Lower (5%)", "CI Upper (95%)", "Risk Level"]
    write_header_row(ws4, 2, mc_headers)

    for i, r in enumerate(rankings):
        row_num = 3 + i
        fill = alt_fill if i % 2 == 0 else PatternFill("solid", fgColor=WHITE)
        # Risk color highlight
        if r["risk_level"] == "Low":
            risk_fill = PatternFill("solid", fgColor="D4EDDA")
        elif r["risk_level"] == "Medium":
            risk_fill = PatternFill("solid", fgColor="FFF3CD")
        else:
            risk_fill = PatternFill("solid", fgColor="F8D7DA")

        vals = [r["rank"], r["location"], r["state"],
                r["composite_score"], r["monte_carlo_mean"], r["monte_carlo_std"],
                r["ci_lower"], r["ci_upper"], r["risk_level"]]
        for col, v in enumerate(vals, 1):
            cell = ws4.cell(row=row_num, column=col, value=v)
            cell.font = body_font
            cell.alignment = center
            cell.fill = risk_fill if col == 9 else fill
            cell.border = border
        ws4.row_dimensions[row_num].height = 16

    set_col_widths(ws4, {
        "A": 6, "B": 22, "C": 16,
        "D": 16, "E": 12, "F": 12,
        "G": 14, "H": 14, "I": 12
    })

    # Save to BytesIO
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/default-data", methods=["GET"])
def default_data():
    try:
        data = load_default_data()
        return jsonify({"success": True, "data": data, "total": len(data)})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"success": False, "error": "No file selected"}), 400

    allowed = {".xlsx", ".xls", ".csv"}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed:
        return jsonify({"success": False, "error": "Only .xlsx, .xls, .csv files are accepted"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    try:
        if ext in (".xlsx", ".xls"):
            # Try to read like the normalized dataset
            wb = openpyxl.load_workbook(filepath)
            ws = wb.active
            # Find header row
            header_row = None
            for i, row in enumerate(ws.iter_rows(min_row=1, max_row=10, values_only=True), 1):
                if row[0] is not None and str(row[0]).strip().lower() in ("region", "south", "north", "west", "east"):
                    header_row = i
                    break
            if header_row is None:
                header_row = 1

            locations = []
            for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
                if row[0] is None or row[2] is None:
                    continue
                try:
                    loc = {
                        "region": str(row[0]).strip(),
                        "state": str(row[1]).strip(),
                        "location": str(row[2]).strip(),
                        "vendor_base": float(row[3]) if row[3] is not None else 0.0,
                        "manpower": float(row[4]) if row[4] is not None else 0.0,
                        "capex": float(row[5]) if row[5] is not None else 0.0,
                        "govt_tax": float(row[6]) if row[6] is not None else 0.0,
                        "logistics": float(row[7]) if row[7] is not None else 0.0,
                        "economies_scale": float(row[8]) if row[8] is not None else 0.0,
                    }
                    locations.append(loc)
                except (TypeError, ValueError):
                    continue
        else:
            df = pd.read_csv(filepath)
            col_map = {
                "region": "region", "state": "state", "location": "location",
                "vendor base score (0-100)": "vendor_base", "vendor_base": "vendor_base",
                "manpower": "manpower", "capex": "capex",
                "govt / tax sops": "govt_tax", "govt_tax": "govt_tax",
                "logistics cost": "logistics", "logistics": "logistics",
                "economies of scale": "economies_scale", "economies_scale": "economies_scale",
            }
            df.columns = [col_map.get(c.lower().strip(), c.lower().strip()) for c in df.columns]
            locations = df.to_dict(orient="records")

        return jsonify({"success": True, "data": locations, "total": len(locations),
                        "filename": filename})
    except Exception as e:
        return jsonify({"success": False, "error": f"Failed to parse file: {str(e)}"}), 500


@app.route("/optimize", methods=["POST"])
def optimize():
    try:
        body = request.get_json(force=True)
        weights_raw = body.get("weights", {})
        constraints = body.get("constraints", {})
        scenario = body.get("scenario", "base")
        custom_data = body.get("data", None)

        # Validate / default weights
        weights = {}
        for c in CRITERIA:
            weights[c] = float(weights_raw.get(c, 100 / len(CRITERIA)))

        # Normalize weights to sum to 100
        total_w = sum(weights.values())
        if total_w > 0:
            weights = {k: (v / total_w) * 100 for k, v in weights.items()}

        # Load data
        data = custom_data if custom_data else load_default_data()

        rankings, feasible_count = run_optimization(data, weights, constraints, scenario)

        return jsonify({
            "success": True,
            "rankings": rankings,
            "scenario": scenario,
            "total_locations": len(data),
            "feasible_locations": feasible_count,
            "applied_weights": weights,
        })
    except Exception as e:
        import traceback
        return jsonify({"success": False, "error": str(e), "trace": traceback.format_exc()}), 500


@app.route("/export", methods=["GET"])
def export():
    try:
        # Re-run optimization with default params for export
        # Accept query params for scenario
        scenario = request.args.get("scenario", "base")
        weights = {c: 100 / len(CRITERIA) for c in CRITERIA}
        data = load_default_data()
        rankings, _ = run_optimization(data, weights, {}, scenario)
        excel_bytes = build_excel_report(rankings, scenario, weights)
        return send_file(
            excel_bytes,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="Plant_Location_Optimization_Report.xlsx",
        )
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/export-custom", methods=["POST"])
def export_custom():
    """Export with user-specified weights and scenario."""
    try:
        body = request.get_json(force=True)
        weights_raw = body.get("weights", {})
        constraints = body.get("constraints", {})
        scenario = body.get("scenario", "base")
        custom_data = body.get("data", None)

        weights = {}
        for c in CRITERIA:
            weights[c] = float(weights_raw.get(c, 100 / len(CRITERIA)))
        total_w = sum(weights.values())
        if total_w > 0:
            weights = {k: (v / total_w) * 100 for k, v in weights.items()}

        data = custom_data if custom_data else load_default_data()
        rankings, _ = run_optimization(data, weights, constraints, scenario)
        excel_bytes = build_excel_report(rankings, scenario, weights)

        return send_file(
            excel_bytes,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="Plant_Location_Optimization_Report.xlsx",
        )
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    app.run()
