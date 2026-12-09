# Prototype results

All results on this page use deterministic synthetic fixtures. They validate the
protocol implementation; they do not measure frontier-agent or hardware performance.

## Optimization environment

The reference optimizer found a valid simulated configuration with a 25.4% decode
improvement against the stronger neighboring control. It passed exact-output,
memory, stability, TTFT, and prefill-throughput gates. A deliberately faster
`unsafe_fast_math` configuration was rejected for changing the output digest.

## Trace reconstruction

| Case | Initial-request baseline | Correction-aware reference |
| --- | ---: | ---: |
| Later constraint correction | 0.486, not faithful | 1.000, faithful |
| Environment-only failure | 0.000, not faithful | 1.000, faithful |
| **Mean** | **0.243** | **1.000** |

The initial-request baseline recovers only the stated objective and starting state.
It ignores later constraints and assumes every requested optimization session is
valuable. The reference manifest includes later corrections and rejects sessions
that contain no model behavior or valid performance measurement.

## Reproduce

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 scripts/baseline_agent.py tasks/decode_graphs_v0
PYTHONPATH=src python3 scripts/reconstruction_baselines.py
```

