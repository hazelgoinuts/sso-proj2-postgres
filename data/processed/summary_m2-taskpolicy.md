| variant | conf | workload | clients | protocol | taskpolicy | n | tps | p95_ms | instr/tx | cyc/tx | user_us/tx | sys_us/tx | ipc_P | ipc_E | P_share | ghz | srv_cores | srv_runq_s | cli_cores | ckpt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| o2 | default | select | 16 | simple |  | 3 | 234954 ±0.5% | 0.108 ±1.9% | 142875 ±0.0% | 99400 | 19.2 ±0.0% | 12.5 | 1.68 | 1.07 | 0.702 | 3.13 | 7.46 | 24 | 2.26 | 0 |
| o2 | default | select | 16 | simple |  client:-b | 3 | 206660 ±0.7% | 0.115 ±0.9% | 146226 ±0.1% | 100706 | 17.9 ±0.6% | 13.6 | 1.65 | 1.02 | 0.786 | 3.18 | 6.52 | 13.7 | 2.6 | 0 |
| o2 | default | select | 16 | simple |  client:-c utility | 3 | 219463 ±0.4% | 0.118 ±0.8% | 142396 ±0.0% | 94556 | 18.1 ±0.7% | 11.5 | 1.75 | 1.01 | 0.779 | 3.2 | 6.45 | 10.1 | 2.37 | 0 |

± is half the min–max range relative to the median. `*` marks groups not measured on AC power with low-power mode off.
