| variant | conf | workload | clients | protocol | taskpolicy | n | tps | p95_ms | instr/tx | cyc/tx | user_us/tx | sys_us/tx | ipc_P | ipc_E | P_share | ghz | srv_cores | srv_runq_s | cli_cores | ckpt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ltopgo-all | sb1g | select | 16 | prepared |  | 5 | 362618 ±1.0% | 0.072 ±0.7% | 57894 ±0.5% | 45325 | 8.19 ±0.7% | 6.2 | 1.47 | 0.941 | 0.729 | 3.16 | 5.23 | 35 | 3.37 | 0 |
| o2 | default | select | 16 | simple |  | 5 | 235646 ±0.7% | 0.109 ±2.3% | 143128 ±0.1% | 100040 | 19.2 ±0.8% | 12.8 | 1.68 | 1.07 | 0.694 | 3.12 | 7.55 | 31.6 | 2.24 | 0 |

± is half the min–max range relative to the median. `*` marks groups not measured on AC power with low-power mode off.
