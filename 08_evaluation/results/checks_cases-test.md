# Baseline and strict re-grade of the final run

## Rule baseline, no model

Root cause right in 20 of 31 diagnose and fix tasks (64.5%).

| Fault | Tasks | Root cause right |
|---|---:|---:|
| config_route_flood | 4 | 0 |
| crowd_surge | 2 | 2 |
| ddos_attack | 2 | 0 |
| dns_failure | 2 | 2 |
| fiber_cut | 2 | 2 |
| firewall_change | 3 | 0 |
| iot_compromise | 2 | 2 |
| pci_conflict | 2 | 2 |
| signalling_storm | 2 | 2 |
| sleeping_cell | 2 | 2 |
| slice_qos | 2 | 0 |
| time_fault | 2 | 2 |
| unauthorized_access | 2 | 2 |
| upstream_loss | 2 | 2 |

## Strict re-grade of the diagnoses

Path: every asset of the path named. Evidence: at least two facts of the fault. Task-level means.

| Model | Tasks | Runs | Path, any asset | Path, every asset | Evidence, one fact | Evidence, two facts |
|---|---:|---:|---:|---:|---:|---:|
| haiku | 16 | 46 | 100.0% | 93.8% | 100.0% | 100.0% |
| luna | 16 | 17 | 100.0% | 87.5% | 100.0% | 100.0% |
| gemma | 16 | 41 | 100.0% | 85.4% | 95.8% | 68.8% |
| nemotron | 16 | 36 | 100.0% | 93.8% | 97.9% | 91.7% |
