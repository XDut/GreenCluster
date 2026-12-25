# GreenCluster

**Predictive Carbon- and Cost-Aware GPU Cluster Scheduling Engine**

GreenCluster is a runnable AI infrastructure research prototype, inspired by energy observability systems such as CodeCarbon and by carbon-aware cluster scheduling. Unlike an emissions logger, it chooses a GPU and a start time subject to memory, deadline and optional cost/carbon budgets. It includes a model-based scheduler, synthetic trace replay, baseline policies, and an optional real NVIDIA device power profiler.

## Quick start

**Browser demo:** Open `greencluster.html` in a browser. No installation, server or internet connection is required. The normal and stress experiments are in the Reference experiments tab.


Requires Python 3.10+; the scheduling and benchmarking code has no external Python dependencies. From the extracted project directory:

```bash
python -m unittest discover -s tests -v
python -m greencluster schedule examples/scenario.json --out schedule.json
python -m greencluster benchmark --jobs 120 --seeds 42 43 44 45 46 --out reports/my_run
```

Open `reports/my_run/dashboard.html` in a browser. The included `reports/benchmark/` and `reports/stress/` are already generated. Each contains per-seed CSV, aggregate CSV/JSON, all placements/rejections and a Markdown report. Both reference dashboards are unified in `greencluster.html`. New CLI runs also generate an HTML report.

Optional editable installation: `python -m pip install -e .` (may require setuptools/build tools). No installation is needed for the commands above.

## Architecture

```text
Job specification + GPU inventory + forecast carbon trace
                           |
                  Runtime/power predictor
                           |
           Feasible placement candidate generator
             / memory / deadline / budget / gaps
                           |
            Normalized multi-objective policy
                           |
              Non-overlapping GPU reservations
                           |
              Realized trace evaluation (offline)
                           |
           CSV / JSON / benchmark dashboard

Optional hardware path:
  User workload -> NVIDIA device power sampler -> JSON profile
  Profile JSON -> job-specific runtime/power estimates -> scheduler
```

The simulation is an online-arrival, non-preemptive reservation system: jobs are considered in arrival order, without knowledge of later jobs. A forecast of future grid intensity is supplied to all policies; realized intensity is used only for evaluation. Forecasts are fixed for the scenario, not updated at each arrival. The engine can reserve future execution windows and backfill free intervals without overlapping existing reservations.

### Objective

For a candidate, let `T = finish - arrival`, `E = duration_hours * power_w / 1000`, `C = integral(power_kW * forecast_gCO2e_per_kWh dt)`, and `M = duration_hours * hourly_usd`. Each objective is min-max normalized across the feasible candidates for the current job; a constant objective contributes zero. GreenCluster minimizes `0.25*T_norm + 0.20*E_norm + 0.35*C_norm + 0.20*M_norm` by default. This is a greedy heuristic, not a global optimum or an original published algorithm. Cost rates are assumed all-in active compute prices, so electricity is not separately added.

The search includes both endpoints of free intervals, carbon-trace boundaries, and boundaries shifted by job duration. For a hard forecast carbon budget, exact piecewise-linear crossing points are also considered. The fixed-duration, constant-power carbon model makes these sufficient to search each feasible gap for the objective used here. The policy rejects jobs with no feasible placement; it does not silently violate constraints.

### Baselines

All six policies use the same candidates and hard constraints. `fifo` chooses the earliest available start (GPU ID breaks ties); `fastest` chooses earliest completion; `cheapest`, `energy`, and `carbon` minimize their named objective with completion-time tie breaking; `greencluster` balances all four objectives. This FIFO is an earliest-start reservation baseline, not a reproduction of a production Slurm queue.

```bash
python -m greencluster benchmark --jobs 120 --forecast-error 0.30 --weights 0.40 0.15 0.30 0.15 --out reports/sensitivity
python -m greencluster generate --jobs 200 --seed 7 --out custom.json
python -m greencluster schedule custom.json --policy carbon --out carbon_plan.json
```

## Scenario format

`examples/scenario.json` contains a complete example. Times are hours from trace start. Carbon intensity is gCO2e/kWh, power is watts, cost is USD per active GPU-hour. A GPU has an ID, hardware kind, VRAM, relative speed, active reference power, price, and region. A job has arrival, absolute deadline, reference work (hours), minimum VRAM, workload label and power factor. Optional fields: `max_cost_usd`, `max_carbon_g`, `profiles` (per-hardware kind overrides). The carbon object contains equally sized forecast and realized arrays per region plus `step_hours`. Intensity is constant within each step.

Example job with a measured-profile override:

```json
{
  "id": "training-001", "arrival": 0, "deadline": 4,
  "work": 1.5, "memory_gb": 12, "workload": "training",
  "max_cost_usd": 5, "max_carbon_g": 200,
  "profiles": {"efficient": {"runtime_hours": 1.2, "power_w": 190}}
}
```

When an override is absent, the predictor uses `work / gpu.speed` and `gpu.power_w * job.power_factor`. This is an explicit analytic model, not a trained ML predictor. Profile overrides can be derived from measurements of the same workload on different hardware; do not use unrelated workload measurements as interchangeable predictions.

## Real NVIDIA telemetry (optional)

On a host with NVIDIA drivers and a working `nvidia-smi`, choose a physical GPU and run your workload:

```bash
python -m greencluster profile --gpu 0 --interval 0.5 --out profile.json -- python examples/torch_workload.py --device cuda:0 --steps 100
```

The example requires a separately installed CUDA-enabled PyTorch build. You can instead use any executable workload. The sampler selects a GPU to monitor; it does **not** assign that GPU to the child process. Ensure device selection matches the workload and avoid concurrent GPU activity when estimating job-level energy.

The resulting JSON contains sampled power, memory, utilization, sampling window, integrated kWh and mean watts. To populate the override, use sampling-window seconds / 3600 for an approximate runtime and `mean_power_w` for average power. Repeat runs for robust estimates. Energy uses trapezoidal integration of device power; measurements include idle/other GPU activity and exclude CPU, host, cooling, networking and embodied emissions. Sampling overhead and device power sensor limitations affect accuracy. No real GPU was available in the development environment, so this hardware path has not been validated end to end; the integration math has a unit test.

## Results and interpretation

`reports/benchmark`: 5 seeds, 120 jobs/seed, six hypothetical GPUs, two hypothetical grid regions, 15% multiplicative forecast noise standard deviation. `reports/stress`: same design with 260 jobs/seed. All values are simulated, not hardware benchmark results. Compare completion rates and per-job carbon along with totals. A policy can consume less simply by admitting fewer jobs. The dashboard reports reserved occupancy, not measured GPU utilization. The realized trace is synthetic; neither actual carbon emissions nor cost savings have been measured.

For a stronger research evaluation, collect real hardware profiles, use time-stamped historical grid forecasts and realized grid data, add stronger scheduling baselines, sweep weights and forecast errors, measure performance under heavy load, and compare matched job sets. Record confidence intervals and report prediction error. Avoid tuning weights on the test workload traces.

## Scope and next steps

Implemented: scheduling algorithm, trace replay, budget enforcement, heterogeneous hardware modeling, telemetry sampling, benchmark CLI, dashboard and unit tests. Not implemented: distributed worker agents, Kubernetes/Slurm plugin, real cluster job dispatch, preemption, multi-GPU jobs, GPU sharing, live carbon data, dynamic power capping, fault recovery or learned forecasting. This prototype is single-process and intended for evaluation, not a production orchestrator. It does not claim research novelty over prior carbon-aware schedulers.

A useful next milestone is a real scheduler adapter for a small lab cluster (e.g., Slurm job submission with job status reconciliation), followed by measured comparisons across at least two hardware types. A second milestone is a trained runtime/energy predictor using repeated workload traces. Keep simulation and actual hardware results explicitly separate on a resume.

## Repository layout

- `greencluster/core.py`: placement search, objectives, constraints and metrics
- `greencluster/scenario.py`: scenario schema and seeded synthetic trace generation
- `greencluster/benchmark.py`: six-policy comparisons and report exports
- `greencluster/telemetry.py`: optional NVIDIA device telemetry
- `greencluster/__main__.py`: command line interface
- `examples/`: scenario and optional PyTorch workload
- `tests/`: unit and scheduling-invariant tests
- `reports/`: reproducible example results

## Interactive browser lab (v0.3)

Open `greencluster.html` directly in a JavaScript-enabled browser. The HTML embeds all code, styles, synthetic scenarios, and original benchmark summaries; no server, installation, or network access is required. Use Playground (24 jobs), Standard (120), Stress (260), or Empty cluster. Configure GPU profiles, submit jobs with deadlines and budgets, change objective weights and regional carbon multipliers, and run the scheduler. Play or scrub the 72-hour timeline and inspect placements. Policy comparison recomputes six policies on the current scenario; Reference experiments displays the original multi-seed Python reports. Export JSON or CSV for the last executed simulation.

The browser engine is a JavaScript port of the Python reservation scheduler. Aggregate metrics were checked against Python for all six policies on three embedded scenarios (18 comparisons). Chromium interaction checks passed with network disabled. Direct file URL navigation was restricted by the test environment, so the exact HTML was loaded into Chromium via its document content API. No real GPU workloads are executed by this demo.
