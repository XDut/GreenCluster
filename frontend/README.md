# GreenCluster v0.5 — active browser methodology

The standalone HTML and frontend/index.html are identical, self-contained entry points. Three existing tabs: Cluster Simulation, Policy Comparison, Reference Experiments. Model training is under Optimization settings; historical carbon replay is in the main sidebar. No Research Lab tab.

## Shared objective

Lexicographically maximize admitted count |S|, then minimize J = sum over admitted jobs j of (w_T T_j/N_T + w_E E_j/N_E + w_C C_j/N_C + w_M M_j/N_M). Defaults 0.25, 0.20, 0.35, 0.20; slider values divided by 100, not normalized to sum to one. T is finish minus arrival in hours, E is estimated energy in kWh, C is forecast carbon in grams CO2e, M is active compute cost in USD. N values are scenario-wide maxima across feasible empty-reservation continuous candidates, floored at 1; N_T also includes maximum deadline minus arrival. Scales are recomputed on execution and shared across the eight policy scores. Subset experiments recompute their own scales.

Constraints: single GPU per job, non-preemptive, compatible VRAM, arrival/deadline and 72-hour horizon, non-overlap, optional cost and forecast carbon budgets. Shared greedy selects feasible placements sequentially on integer-hour start candidates; it is a heuristic, not guaranteed to maximize admissions. Branch-and-bound searches the same candidates jointly, seeded with the greedy incumbent, maximizing count before minimizing J. It proves optimality only if search completes within 50,000 nodes / 750 ms. The six legacy policies use original continuous candidate rules and are evaluated on the shared score; their search space differs. Compare admissions before J and account for differing admitted sets.

## Prediction and carbon

Analytical/profile estimates remain default. Optional session-local log-space ridge regression predicts runtime and energy; group-held-out validation compares MAE/RMSE with analytical baseline, then refits all data. Out-of-domain features or unknown hardware/workload fall back to analytical/profile estimates. Training requires measured CSV; synthetic smoke tests are not physical validation. Carbon forecasts drive scheduling; realized trace is for evaluation only. Optional GB historical API or 144 consecutive half-hour UTC CSV records replay one national trace for both regions (with configurable multipliers). Internet is needed only for API access; live connectivity remains unverified.

## Reference experiments and scope

Archived six-policy Python reports use synthetic traces, analytical estimates and the old per-job min-max objective; they are not evidence for the new browser methods. The original Python CLI and reports remain unchanged and are legacy reference implementations. The active browser application does not run Python or use a backend. The older split CSS/JS files are archival and not loaded by the active HTML. No actual cluster dispatch, general-purpose MILP solver or measured-data ML validation is claimed.

Open index.html directly or publish this folder on a static host. The active HTML embeds its own styles and scripts; css/ and js/ are archived v0.3 assets.
