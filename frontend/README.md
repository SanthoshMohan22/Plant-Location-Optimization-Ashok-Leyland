# Frontend — Plant Location Optimizer

Single-page dashboard built with HTML, CSS, and vanilla JavaScript.

## Structure

```
frontend/
├── templates/
│   └── index.html      ← Main dashboard (served by Flask)
└── static/
    ├── style.css        ← Dark navy/orange theme, responsive layout
    └── app.js           ← All UI logic, charts, API calls
```

## Design

- **Color scheme:** Dark navy (`#1b2a4a`) + Ashok Leyland orange (`#e8611a`)
- **Charts:** Chart.js 4.x (Bar, Radar, Scatter, Grouped Bar)
- **No build step** — pure HTML/CSS/JS, served directly by Flask

## Key JS Functions in `app.js`

| Function | Description |
|---|---|
| `buildWeightSliders()` | Renders 6 criteria weight sliders |
| `onWeightChange()` | Auto-balances all sliders to sum to 100% |
| `buildConstraintSliders()` | Renders 6 minimum threshold sliders |
| `handleFileUpload()` | Drag-and-drop / click upload handler |
| `runOptimization()` | Calls `/optimize` API and renders all results |
| `renderTop5Cards()` | Renders top 5 recommendation cards |
| `renderBarChart()` | All-locations composite score bar chart |
| `renderRadarChart()` | Top 3 criteria comparison radar chart |
| `renderScatterChart()` | Score vs risk Monte Carlo scatter plot |
| `renderScenarioChart()` | 3-scenario grouped bar chart |
| `renderTable()` | Full sortable/filterable rankings table |
| `exportExcel()` | Calls `/export-custom` and downloads file |

## CSS Variables

All colors and spacing use CSS custom properties defined in `:root` in `style.css`.
To retheme, update the variables at the top of the file.
