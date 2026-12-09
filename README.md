# TraceGym

[![tests](https://github.com/kapilcdave/tracegym/actions/workflows/tests.yml/badge.svg)](https://github.com/kapilcdave/tracegym/actions/workflows/tests.yml)

TraceGym turns messy inference-optimization traces into reproducible environments
for training and evaluating agents.

Its research question is not merely whether an agent can make inference faster.
It asks whether a record of real optimization work contains a valuable task, and
whether that task can be reconstructed without losing the corrections, constraints,
failed experiments, or evaluator defects that made the original work difficult.

An environment gives an agent an objective, baseline configuration, operational
evidence, tools, constraints, and a limited experiment budget. A submission is
accepted only when its improvement survives repeated held-out measurements plus
correctness, memory, and stability gates. Every interaction is recorded as a
portable JSONL production trace.

KLLM is a separate project. It may later provide real workloads and source traces,
but it is not part of TraceGym.

## Why this project exists

The existing [InferenceBench](https://inferencebench.ai/) asks agents to optimize
an inference server from a clean environment under a fixed compute budget.
TraceGym targets the complementary data problem: converting traces left by such
work into new, faithful, non-gameable environments.

TraceGym is designed to expose failures that clean task specifications hide:

- a later correction materially changes the user's original objective;
- an apparent model failure was actually a broken environment;
- noise, cache state, or token accounting creates a false win;
- a fast configuration silently changes model output;
- an evaluator omits a real constraint and rewards the wrong behavior;
- the final artifact works, but the trace is too incomplete to reproduce it.

## Runnable protocol prototype

The included `decode_graphs_v0` task is a CPU-only deterministic simulation. It
tests TraceGym's trace and verifier contracts without pretending to be a hardware
result. Real containerized server traces are the next milestone.

Python 3.9+ is sufficient and there are no runtime dependencies:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .

tracegym describe tasks/decode_graphs_v0
cp tasks/decode_graphs_v0/baseline.json candidate.json
tracegym run tasks/decode_graphs_v0 candidate.json --label probe
tracegym evaluate tasks/decode_graphs_v0 candidate.json
```

Run the reference optimizer:

```bash
PYTHONPATH=src python3 scripts/baseline_agent.py tasks/decode_graphs_v0
tracegym trace-check .runs/baseline-agent/trace.jsonl
```

The baseline changes one variable at a time, records rejected experiments, and
submits its best configuration.

## Trace reconstruction benchmark

The reconstruction suite scores whether a system can turn a source trace into a
faithful environment manifest. It measures task selection, recovered objectives
and constraints, evidence selection, failure attribution, and reset-state recovery.

```bash
PYTHONPATH=src python3 scripts/reconstruction_baselines.py
tracegym reconstruct-evaluate \
  reconstruction_cases/late_correction \
  reconstruction_cases/late_correction/reference_submission.json
```

The two synthetic development cases establish scorer behavior:

| Baseline | Mean score | Faithful reconstructions |
| --- | ---: | ---: |
| Initial-request only | 0.243 | 0/2 |
| Correction-aware reference | 1.000 | 2/2 |

The first case requires recovering constraints introduced after an apparent speed
win. The second must be rejected because a missing model artifact prevented any
model behavior from being observed. These are protocol checks, not results about
frontier agents.

## Environment contract

Each environment contains:

- `task.json`: recovered objective, budget, constraints, and metrics;
- `baseline.json`: reset state reconstructed from the source trace;
- `README.md`: the agent-visible operating instructions;
- a workload adapter or simulator;
- a held-out verifier.

Final evaluation uses control A, candidate, and control B, with a median of at
least six samples per arm. It reports improvement against the stronger control,
correctness and stability gates, resource-limit compliance, protected-metric
regressions, and progress toward a declared practical ceiling.

See [docs/BENCHMARK.md](docs/BENCHMARK.md) for the protocol and release criteria.

## Status

This repository is a runnable v0 protocol, not a published empirical result. It
currently contains one simulated public environment, two synthetic reconstruction
cases, ten tests, a trace validator, and reference baselines. Claims about agents
or hardware require the planned real-trace task suite.

