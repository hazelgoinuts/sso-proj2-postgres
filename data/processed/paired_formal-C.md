Paired per-round ratio vs **O2** (median, min..max over rounds)

| config | rounds | tps | p95_ms | user_us/tx |
|---|---|---|---|---|
| LTO `lto/default/tpcb/8/simple` | 5 | -2.1% (-4.9%..+4.2%) | +2.3% (-4.7%..+10.4%) | +1.3% (+0.2%..+2.4%) |
| PGO `pgo-all/default/tpcb/8/simple` | 5 | +0.8% (-2.8%..+13.5%) | -8.8% (-9.7%..+17.8%) | -13.4% (-14.3%..-10.3%) |
| LTO+PGO `ltopgo-all/default/tpcb/8/simple` | 5 | +7.6% (-13.8%..+24.3%) | -8.2% (-21.6%..+41.5%) | -13.2% (-14.5%..-11.1%) |
| sb1g+prepared `o2/sb1g/tpcb/8/prepared` | 5 | +17.5% (+1.5%..+99.3%) | -16.8% (-76.6%..+8.6%) | -33.3% (-34.2%..-31.9%) |
| all `ltopgo-all/sb1g/tpcb/8/prepared` | 5 | +19.3% (+6.5%..+102.3%) | -20.9% (-77.2%..+13.0%) | -42.7% (-47.7%..-41.6%) |

