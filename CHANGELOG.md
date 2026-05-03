# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [1.0.0] — 2025-05-02

### Added
- Initial release of Plant Location Optimization tool for Ashok Leyland
- 28 candidate locations across South, West, and North India
- Multi-Criteria Decision Model (MCDM) with 6 weighted criteria:
  - Vendor Base, Manpower, CAPEX, Govt/Tax SOPs, Logistics Cost, Economies of Scale
- AHP-style weight normalization with auto-balancing sliders
- Constraint filtering to eliminate infeasible locations
- Monte Carlo simulation (1,000 iterations, ±10% perturbation) for risk analysis
- Three scenario modes: Base Case, Cost-Optimized, Growth-Focused
- Dynamic web dashboard (Flask + Chart.js)
  - Top 5 recommendation cards with rank, score, risk, confidence interval
  - Bar chart — all 28 locations ranked
  - Radar chart — top 3 criteria comparison
  - Scatter plot — score vs risk
  - Scenario comparison grouped bar chart
  - Sortable and filterable full rankings table
- Dynamic file upload — accepts `.xlsx` and `.csv` custom datasets
- Excel export with 4 formatted sheets:
  - Summary Dashboard
  - Full Rankings
  - Scenario Comparison
  - Monte Carlo Results
- PDF export via browser print
- Separated frontend / backend folder structure
- Dark navy + orange Ashok Leyland brand theme
