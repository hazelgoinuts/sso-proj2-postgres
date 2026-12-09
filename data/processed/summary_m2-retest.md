| variant | conf | workload | clients | protocol | taskpolicy | n | tps | p95_ms | instr/tx | cyc/tx | user_us/tx | sys_us/tx | ipc_P | ipc_E | P_share | ghz | srv_cores | srv_runq_s | cli_cores | ckpt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| o2 | default | tpcb | 8 | prepared |  | 5 | 27007 ±19.5% | 0.399 ±75.8% | 786265 ±5.2% | 512494 | 62.8 ±4.9% | 94.2 | 1.81 | 0.785 | 0.868 | 3.27 | 4.14 | 31.1 | 1.72 | 7 |
| o2 | default | tpcb | 8 | simple |  | 5 | 23474 ±20.9% | 0.451 ±93.3% | 1010614 ±0.6% | 636468 | 95.1 ±3.1% | 100 | 1.85 | 0.86 | 0.857 | 3.27 | 4.6 | 27.9 | 1.54 | 6 |
| o2 | sb1g | tpcb | 8 | simple |  | 5 | 22250 ±13.6% | 0.438 ±9.6% | 964376 ±0.2% | 600485 | 92.3 ±0.7% | 91.2 | 1.86 | 0.874 | 0.858 | 3.26 | 4.05 | 25.9 | 1.42 | 6 |

± is half the min–max range relative to the median. `*` marks groups not measured on AC power with low-power mode off.
