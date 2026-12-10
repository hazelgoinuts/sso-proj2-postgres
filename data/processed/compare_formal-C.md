# Comparisons for formal-C

## Read-only, 16 clients: each layer alone vs. as shipped

Baseline **O2** = `o2/default/select/16/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| LTO `lto/default/select/16/simple` | 5 | 2.203e+05 (-1.2%) 噪声内 | 0.121 (-0.8%) 噪声内 | 1.399e+05 (-2.5%) **成立** | 19.49 (+3.0%) **成立** | 1.01e+05 (+2.0%) 噪声内 | 12.43 (+0.5%) 噪声内 |
| PGO `pgo-all/default/select/16/simple` | 5 | 2.349e+05 (+5.4%) **成立** | 0.113 (-7.4%) 噪声内 | 1.334e+05 (-7.1%) **成立** | 16.36 (-13.5%) **成立** | 9.1e+04 (-8.1%) **成立** | 12.36 (-0.1%) 噪声内 |
| LTO+PGO `ltopgo-all/default/select/16/simple` | 5 | 2.333e+05 (+4.7%) **成立** | 0.115 (-5.7%) **成立** | 1.199e+05 (-16.5%) **成立** | 16.57 (-12.4%) **成立** | 9.181e+04 (-7.3%) **成立** | 12.41 (+0.3%) 噪声内 |
| sb1g `o2/sb1g/select/16/simple` | 5 | 2.568e+05 (+15.2%) **成立** | 0.105 (-13.9%) **成立** | 1.264e+05 (-11.9%) **成立** | 17.89 (-5.4%) **成立** | 8.249e+04 (-16.7%) **成立** | 8.188 (-33.8%) **成立** |
| prepared `o2/default/select/16/prepared` | 5 | 2.874e+05 (+28.9%) **成立** | 0.096 (-21.3%) **成立** | 8.726e+04 (-39.2%) **成立** | 10.77 (-43.1%) **成立** | 6.773e+04 (-31.6%) **成立** | 10.54 (-14.8%) **成立** |
| sb1g+prepared `o2/sb1g/select/16/prepared` | 5 | 3.404e+05 (+52.8%) **成立** | 0.08 (-34.4%) **成立** | 6.988e+04 (-51.3%) **成立** | 9.607 (-49.2%) **成立** | 5.043e+04 (-49.1%) **成立** | 6.198 (-49.9%) **成立** |
| all `ltopgo-all/sb1g/select/16/prepared` | 5 | 3.556e+05 (+59.5%) **成立** | 0.077 (-36.9%) **成立** | 5.831e+04 (-59.4%) **成立** | 8.423 (-55.5%) **成立** | 4.637e+04 (-53.2%) **成立** | 6.167 (-50.1%) **成立** |

## Read-only, 16 clients: compiler layer on top of the tuned application/config

Baseline **O2** = `o2/sb1g/select/16/prepared` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| LTO `lto/sb1g/select/16/prepared` | 5 | 3.394e+05 (-0.3%) 噪声内 | 0.079 (-1.3%) 噪声内 | 6.685e+04 (-4.3%) **成立** | 9.748 (+1.5%) 噪声内 | 5.126e+04 (+1.7%) 噪声内 | 6.231 (+0.5%) 噪声内 |
| PGO `pgo-all/sb1g/select/16/prepared` | 5 | 3.533e+05 (+3.8%) **成立** | 0.076 (-5.0%) 噪声内 | 6.479e+04 (-7.3%) **成立** | 8.726 (-9.2%) **成立** | 4.691e+04 (-7.0%) **成立** | 6.013 (-3.0%) **成立** |
| LTO+PGO `ltopgo-all/sb1g/select/16/prepared` | 5 | 3.556e+05 (+4.4%) 噪声内 | 0.077 (-3.8%) 噪声内 | 5.831e+04 (-16.5%) **成立** | 8.423 (-12.3%) **成立** | 4.637e+04 (-8.0%) **成立** | 6.167 (-0.5%) 噪声内 |

## Read-only, 16 clients: application/config layer on top of LTO+PGO

Baseline **none** = `ltopgo-all/default/select/16/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| sb1g `ltopgo-all/sb1g/select/16/simple` | 5 | 2.708e+05 (+16.1%) **成立** | 0.098 (-14.8%) **成立** | 1.026e+05 (-14.5%) **成立** | 15.46 (-6.7%) **成立** | 7.522e+04 (-18.1%) **成立** | 8.186 (-34.0%) **成立** |
| prepared `ltopgo-all/default/select/16/prepared` | 5 | 3.001e+05 (+28.7%) **成立** | 0.091 (-20.9%) **成立** | 7.588e+04 (-36.7%) **成立** | 9.445 (-43.0%) **成立** | 6.361e+04 (-30.7%) **成立** | 10.53 (-15.1%) **成立** |
| both `ltopgo-all/sb1g/select/16/prepared` | 5 | 3.556e+05 (+52.4%) **成立** | 0.077 (-33.0%) **成立** | 5.831e+04 (-51.4%) **成立** | 8.423 (-49.2%) **成立** | 4.637e+04 (-49.5%) **成立** | 6.167 (-50.3%) **成立** |

## PGO vs ThinLTO+PGO directly (read-only 16 clients, as shipped)

Baseline **PGO** = `pgo-all/default/select/16/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| LTO+PGO `ltopgo-all/default/select/16/simple` | 5 | 2.333e+05 (-0.7%) 噪声内 | 0.115 (+1.8%) 噪声内 | 1.199e+05 (-10.1%) **成立** | 16.57 (+1.3%) 噪声内 | 9.181e+04 (+0.9%) 噪声内 | 12.41 (+0.4%) 噪声内 |

## PGO vs ThinLTO+PGO directly (read-only 16 clients, tuned application/config)

Baseline **PGO** = `pgo-all/sb1g/select/16/prepared` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| LTO+PGO `ltopgo-all/sb1g/select/16/prepared` | 5 | 3.556e+05 (+0.6%) 噪声内 | 0.077 (+1.3%) 噪声内 | 5.831e+04 (-10.0%) **成立** | 8.423 (-3.5%) **成立** | 4.637e+04 (-1.1%) 噪声内 | 6.167 (+2.6%) 噪声内 |

## PGO vs ThinLTO+PGO directly (TPC-B 8 clients, as shipped)

Baseline **PGO** = `pgo-all/default/tpcb/8/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| LTO+PGO `ltopgo-all/default/tpcb/8/simple` | 5 | 2.545e+04 (+6.7%) 噪声内 | 0.417 (-6.1%) 噪声内 | 8.611e+05 (-9.4%) **成立** | 80.05 (-0.6%) 噪声内 | 5.567e+05 (-0.4%) 噪声内 | 88.6 (-0.2%) 噪声内 |

## Read-only, 4 clients (fits the P-cores)

Baseline **O2** = `o2/default/select/4/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| LTO+PGO `ltopgo-all/default/select/4/simple` | 5 | 1.422e+05 (+6.7%) **成立** | 0.04 (-4.8%) 噪声内 | 1.196e+05 (-16.6%) **成立** | 12.38 (-12.9%) **成立** | 6.244e+04 (-7.8%) **成立** | 8.675 (-0.1%) 噪声内 |
| sb1g+prepared `o2/sb1g/select/4/prepared` | 5 | 1.966e+05 (+47.5%) **成立** | 0.033 (-21.4%) **成立** | 7.076e+04 (-50.6%) **成立** | 7.633 (-46.3%) **成立** | 3.836e+04 (-43.4%) **成立** | 5.299 (-39.0%) **成立** |
| all `ltopgo-all/sb1g/select/4/prepared` | 5 | 2.058e+05 (+54.3%) **成立** | 0.032 (-23.8%) **成立** | 5.941e+04 (-58.5%) **成立** | 6.715 (-52.7%) **成立** | 3.578e+04 (-47.2%) **成立** | 5.349 (-38.4%) **成立** |

## Regression check: TPC-B-like, 8 clients

Baseline **O2** = `o2/default/tpcb/8/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| LTO `lto/default/tpcb/8/simple` | 5 | 2.405e+04 (+3.8%) 噪声内 | 0.452 (-2.6%) 噪声内 | 9.787e+05 (-0.8%) 噪声内 | 93.63 (+1.8%) 噪声内 | 6.081e+05 (+1.6%) 噪声内 | 91.16 (+1.8%) 噪声内 |
| PGO `pgo-all/default/tpcb/8/simple` | 5 | 2.385e+04 (+3.0%) 噪声内 | 0.444 (-4.3%) 噪声内 | 9.499e+05 (-3.7%) **成立** | 80.55 (-12.5%) **成立** | 5.588e+05 (-6.6%) **成立** | 88.76 (-0.9%) 噪声内 |
| LTO+PGO `ltopgo-all/default/tpcb/8/simple` | 5 | 2.545e+04 (+9.9%) 噪声内 | 0.417 (-10.1%) 噪声内 | 8.611e+05 (-12.7%) **成立** | 80.05 (-13.0%) **成立** | 5.567e+05 (-7.0%) **成立** | 88.6 (-1.0%) 噪声内 |
| sb1g+prepared `o2/sb1g/tpcb/8/prepared` | 5 | 2.818e+04 (+21.6%) 噪声内 | 0.375 (-19.2%) 噪声内 | 7.715e+05 (-21.8%) **成立** | 62.65 (-31.9%) **成立** | 4.619e+05 (-22.8%) **成立** | 77.49 (-13.4%) **成立** |
| all `ltopgo-all/sb1g/tpcb/8/prepared` | 5 | 2.96e+04 (+27.8%) 噪声内 | 0.367 (-20.9%) 噪声内 | 6.741e+05 (-31.7%) **成立** | 52.27 (-43.2%) **成立** | 4.236e+05 (-29.2%) **成立** | 75.93 (-15.2%) **成立** |

## PGO training workload, read-only 16 clients, as shipped

Baseline **O2** = `o2/default/select/16/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| trained-sel `pgo-sel/default/select/16/simple` | 5 | 2.364e+05 (+6.1%) **成立** | 0.113 (-7.4%) **成立** | 1.331e+05 (-7.2%) **成立** | 16.28 (-13.9%) **成立** | 9.089e+04 (-8.2%) **成立** | 12.4 (+0.2%) 噪声内 |
| trained-tpcb `pgo-tpcb/default/select/16/simple` | 5 | 2.346e+05 (+5.3%) **成立** | 0.113 (-7.4%) **成立** | 1.335e+05 (-7.0%) **成立** | 16.45 (-13.0%) **成立** | 9.139e+04 (-7.7%) **成立** | 12.29 (-0.6%) 噪声内 |
| trained-all `pgo-all/default/select/16/simple` | 5 | 2.349e+05 (+5.4%) **成立** | 0.113 (-7.4%) 噪声内 | 1.334e+05 (-7.1%) **成立** | 16.36 (-13.5%) **成立** | 9.1e+04 (-8.1%) **成立** | 12.36 (-0.1%) 噪声内 |

## PGO training workload, read-only 16 clients, tuned application/config

Baseline **O2** = `o2/sb1g/select/16/prepared` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| trained-sel(simple) `pgo-sel/sb1g/select/16/prepared` | 5 | 3.526e+05 (+3.6%) **成立** | 0.077 (-3.8%) 噪声内 | 6.524e+04 (-6.6%) **成立** | 8.81 (-8.3%) **成立** | 4.736e+04 (-6.1%) **成立** | 6.078 (-1.9%) 噪声内 |
| trained-stack `pgo-stack/sb1g/select/16/prepared` | 5 | 3.53e+05 (+3.7%) **成立** | 0.077 (-3.8%) 噪声内 | 6.483e+04 (-7.2%) **成立** | 8.722 (-9.2%) **成立** | 4.713e+04 (-6.5%) **成立** | 6.088 (-1.8%) 噪声内 |
| trained-all `pgo-all/sb1g/select/16/prepared` | 5 | 3.533e+05 (+3.8%) **成立** | 0.076 (-5.0%) 噪声内 | 6.479e+04 (-7.3%) **成立** | 8.726 (-9.2%) **成立** | 4.691e+04 (-7.0%) **成立** | 6.013 (-3.0%) **成立** |

## PGO training workload, TPC-B 8 clients

Baseline **O2** = `o2/default/tpcb/8/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| trained-sel `pgo-sel/default/tpcb/8/simple` | 5 | 2.46e+04 (+6.2%) 噪声内 | 0.435 (-6.3%) 噪声内 | 9.648e+05 (-2.2%) 噪声内 | 85.94 (-6.6%) **成立** | 5.785e+05 (-3.3%) 噪声内 | 89.74 (+0.2%) 噪声内 |
| trained-tpcb `pgo-tpcb/default/tpcb/8/simple` | 5 | 2.532e+04 (+9.3%) 噪声内 | 0.428 (-7.8%) 噪声内 | 9.492e+05 (-3.8%) 噪声内 | 81.53 (-11.4%) **成立** | 5.632e+05 (-5.9%) **成立** | 89.18 (-0.4%) 噪声内 |
| trained-all `pgo-all/default/tpcb/8/simple` | 5 | 2.385e+04 (+3.0%) 噪声内 | 0.444 (-4.3%) 噪声内 | 9.499e+05 (-3.7%) **成立** | 80.55 (-12.5%) **成立** | 5.588e+05 (-6.6%) **成立** | 88.76 (-0.9%) 噪声内 |

Smallest change detectable vs **O2** `o2/default/tpcb/8/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx |
|---|---|---|---|---|---|
| LTO `lto/default/tpcb/8/simple` | 5 | ±44.0% | ±261.7% | ±4.1% | ±4.8% |
| PGO `pgo-all/default/tpcb/8/simple` | 5 | ±43.7% | ±244.8% | ±4.1% | ±5.1% |
| LTO+PGO `ltopgo-all/default/tpcb/8/simple` | 5 | ±46.3% | ±261.3% | ±4.1% | ±4.8% |
| sb1g+prepared `o2/sb1g/tpcb/8/prepared` | 5 | ±48.5% | ±244.8% | ±4.5% | ±4.8% |
| all `ltopgo-all/sb1g/tpcb/8/prepared` | 5 | ±49.5% | ±244.8% | ±4.9% | ±4.8% |

