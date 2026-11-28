# GreenCluster frontend

This folder contains the browser UI split out from the original `greencluster.html`.

## Files

- `index.html` — page structure and script/style references.
- `css/style.css` — original styles, including light/dark theme styling.
- `js/data.js` — embedded synthetic scenarios and reference experiment data.
- `js/scheduler.js` — scheduling algorithm functions.
- `js/charts.js` — KPI, timeline, carbon and comparison chart renderers.
- `js/app.js` — UI state, event handlers, simulation orchestration and exports.
- `js/theme.js` — dark/light theme toggle.

## Install into the repository

Copy this entire `frontend/` folder into the **root** of the GreenCluster repository, beside the existing `greencluster/` Python package and `pyproject.toml`.

```text
GreenCluster/
├── frontend/
│   ├── index.html
│   ├── css/
│   └── js/
├── greencluster/
├── pyproject.toml
└── greencluster.html   # keep the original as a backup
```

## Run

Open `frontend/index.html` in a modern browser. The UI is dependency-free and uses local synthetic data; no Python server is required for this browser demo.

The original `greencluster.html` is not modified by this split. All embedded scenario and reference data has been retained in `js/data.js`.
