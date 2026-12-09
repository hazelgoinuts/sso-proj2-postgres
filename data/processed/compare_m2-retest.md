Baseline **base** = `o2/default/tpcb/8/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx | cyc/tx | sys_us/tx |
|---|---|---|---|---|---|---|---|
| prepared `o2/default/tpcb/8/prepared` | 5 | 2.701e+04 (+15.1%) 噪声内 | 0.399 (-11.5%) 噪声内 | 7.863e+05 (-22.2%) **成立** | 62.78 (-34.0%) **成立** | 5.125e+05 (-19.5%) **成立** | 94.15 (-5.9%) 噪声内 |
| sb1g `o2/sb1g/tpcb/8/simple` | 5 | 2.225e+04 (-5.2%) 噪声内 | 0.438 (-2.9%) 噪声内 | 9.644e+05 (-4.6%) **成立** | 92.32 (-2.9%) 噪声内 | 6.005e+05 (-5.7%) 噪声内 | 91.22 (-8.9%) **成立** |

Smallest change detectable vs **base** `o2/default/tpcb/8/simple` (n=5)

| config | n | tps | p95_ms | instr/tx | user_us/tx |
|---|---|---|---|---|---|
| prepared `o2/default/tpcb/8/prepared` | 5 | ±43.3% | ±186.7% | ±4.6% | ±6.4% |
| sb1g `o2/sb1g/tpcb/8/simple` | 5 | ±41.8% | ±186.7% | ±1.2% | ±6.3% |

