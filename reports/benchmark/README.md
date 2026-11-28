# GreenCluster benchmark

Synthetic simulation only. Seeds: [42, 43, 44, 45, 46]; 120 jobs per seed; forecast noise SD: 0.15. Values are means across seeds.

| policy | completed | completion_rate | energy_kwh | actual_carbon_g | carbon_g_per_completed_job | cost_usd | mean_completion_hours | gpu_occupancy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fifo | 119.800 | 0.998 | 38.821 | 16868.519 | 140.791 | 192.995 | 1.073 | 0.292 |
| fastest | 119.600 | 0.997 | 41.076 | 17180.045 | 143.648 | 199.951 | 0.953 | 0.233 |
| cheapest | 120.000 | 1.000 | 36.695 | 17296.354 | 144.136 | 182.288 | 4.028 | 0.317 |
| energy | 120.000 | 1.000 | 33.811 | 14536.865 | 121.141 | 187.899 | 2.898 | 0.328 |
| carbon | 120.000 | 1.000 | 36.571 | 11385.365 | 94.878 | 196.128 | 5.349 | 0.316 |
| greencluster | 120.000 | 1.000 | 34.199 | 12758.067 | 106.317 | 188.243 | 3.169 | 0.341 |

Compare completion rates before interpreting total cost or carbon. The policies do not necessarily complete the same jobs. GPU occupancy is reserved GPU-hours divided by available GPU-hours; it is not measured SM utilization. See runs.csv for per-seed metrics and summary.json for standard deviations.
