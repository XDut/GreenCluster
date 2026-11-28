# GreenCluster benchmark

Synthetic simulation only. Seeds: [42, 43, 44, 45, 46]; 260 jobs per seed; forecast noise SD: 0.15. Values are means across seeds.

| policy | completed | completion_rate | energy_kwh | actual_carbon_g | carbon_g_per_completed_job | cost_usd | mean_completion_hours | gpu_occupancy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fifo | 253.400 | 0.975 | 78.779 | 32755.720 | 129.291 | 407.803 | 1.761 | 0.641 |
| fastest | 248.800 | 0.957 | 78.671 | 32772.407 | 131.743 | 401.416 | 1.862 | 0.597 |
| cheapest | 251.600 | 0.968 | 77.262 | 32545.993 | 129.418 | 398.454 | 5.316 | 0.643 |
| energy | 252.800 | 0.972 | 76.760 | 31774.992 | 125.693 | 404.743 | 4.170 | 0.656 |
| carbon | 238.200 | 0.916 | 72.765 | 28532.744 | 119.854 | 377.753 | 6.317 | 0.597 |
| greencluster | 247.400 | 0.952 | 74.970 | 29909.142 | 120.949 | 393.373 | 4.748 | 0.643 |

Compare completion rates before interpreting total cost or carbon. The policies do not necessarily complete the same jobs. GPU occupancy is reserved GPU-hours divided by available GPU-hours; it is not measured SM utilization. See runs.csv for per-seed metrics and summary.json for standard deviations.
