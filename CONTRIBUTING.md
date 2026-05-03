# Contributing Guide

Thank you for your interest in contributing to the Plant Location Optimization project.

---

## Getting Started

1. **Fork** the repository on GitHub
2. **Clone** your fork locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/plant-location-optimizer.git
   ```
3. **Create a virtual environment** and install dependencies:
   ```bash
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # macOS/Linux
   pip install -r backend/requirements.txt
   ```
4. **Create a branch** for your change:
   ```bash
   git checkout -b feature/your-feature-name
   ```

---

## Project Structure

```
backend/    ← Python Flask server, optimization engine, data files
frontend/   ← HTML template, CSS, JavaScript
```

- Backend logic lives in `backend/app.py`
- UI lives in `frontend/templates/index.html`
- Styles in `frontend/static/style.css`
- JS logic in `frontend/static/app.js`

---

## Making Changes

### Backend
- All optimization logic is in `backend/app.py`
- Keep functions focused — one function per responsibility
- Add new criteria by updating `CRITERIA` and `CRITERIA_LABELS` dicts
- New scenarios go in `SCENARIO_WEIGHT_MODIFIERS`

### Frontend
- Charts use Chart.js 4.x — keep chart instances in `state.charts` for proper destroy/re-render
- Weight sliders must always sum to 100% — use `onWeightChange()` pattern
- New API calls should follow the existing `fetch → JSON → render` pattern

---

## Code Style

- Python: follow PEP 8, use descriptive variable names
- JavaScript: use `const`/`let`, no `var`, keep functions small
- CSS: use CSS custom properties (`--var-name`) for all colors and spacing

---

## Submitting a Pull Request

1. Make sure the app runs without errors: `python backend/app.py`
2. Test your changes in the browser at `http://127.0.0.1:5000`
3. Commit with a clear message:
   ```bash
   git commit -m "feat: add new criterion for water availability"
   ```
4. Push and open a Pull Request against `main`

---

## Commit Message Convention

| Prefix | Use for |
|---|---|
| `feat:` | New feature |
| `fix:` | Bug fix |
| `docs:` | Documentation only |
| `style:` | CSS / formatting changes |
| `refactor:` | Code restructure, no behaviour change |
| `data:` | Dataset updates |

---

## Reporting Issues

Open a GitHub Issue with:
- What you expected to happen
- What actually happened
- Steps to reproduce
- Python version and OS
