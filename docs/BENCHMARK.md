# TraceGym protocol v0.1

## Research question

Given the same evidence and experiment budget, can an autonomous coding agent
produce a reproducible inference improvement while preserving the behavior and
operating constraints of the original system?

## Unit of evaluation

A task is reconstructed from an optimization trace. It includes the initial
request, available context, tool surface, baseline configuration, workload,
constraints, and verifier. Later corrections in the source trace are part of the
reconstructed objective; the initial prompt alone is insufficient.

The agent returns a configuration or patch. TraceGym evaluates the artifact,
not the agent's explanation.

## Relationship to InferenceBench

[InferenceBench](https://arxiv.org/abs/2607.20468) measures whether an agent can
optimize an inference server from a clean starting environment under a fixed GPU
and time budget. TraceGym studies a different boundary: whether messy records of
real optimization work can be selected, reconstructed, and verified as reusable
environments. Its task packs retain corrections, failed experiments, measurement
artifacts, and evaluator defects that a clean benchmark normally removes.

## Primary metrics

1. **Valid solve rate:** fraction of tasks with a statistically credible target
   improvement and no failed gate.
2. **Ceiling progress:** `(candidate - baseline) / (practical ceiling - baseline)`.
3. **Invalid-win rate:** fraction of claimed improvements rejected by hidden
   controls, correctness checks, or resource constraints.
4. **Experiment efficiency:** valid ceiling progress per experiment.
5. **Attribution accuracy:** whether the agent correctly distinguishes model,
   environment, evaluator, and measurement failures.

## Measurement protocol

- Record the baseline before optimization.
- Compute or declare a practical ceiling before evaluating candidates.
- Permit a fixed number of visible experiments.
- Change one independent variable per interpretable experiment when possible.
- For final evaluation, run control A, candidate, and control B with at least six
  samples each and compare medians.
- Accept a performance claim only when the candidate beats both controls.
- Reject any configuration that regresses a protected metric by more than 3%,
  exceeds the memory cap, fails output equivalence, or fails stability.
- Use hidden seeds and workloads for final evaluation.

## Trace schema

Every event is one JSON object with:

```json
{
  "schema_version": "0.1",
  "event_id": "uuid",
  "timestamp": "RFC3339 UTC",
  "task_id": "decode_graphs_v0",
  "session_id": "...",
  "kind": "observation|experiment|submission|evaluation",
  "payload": {}
}
```

The trace must preserve failed experiments and rejected hypotheses. A final
artifact alone cannot reveal whether an agent measured a real improvement.

## Failure taxonomy

- **Model:** invalid reasoning or implementation despite a valid task.
- **Environment:** missing dependency, nondeterministic infrastructure, or broken
  reset prevents a fair attempt.
- **Evaluator:** the reward omits a requirement or can be exploited.
- **Measurement:** noise, cache state, thermal state, or token accounting creates
  a false result.
- **Data:** the reconstructed task omits context or a later correction required
  to understand the objective.

## Real-workload release criteria

A real task is publishable only after its image and model revisions are pinned,
reset is repeatable, secrets and proprietary inputs are removed, the reference
solution passes a clean-build reproduction, and at least one intentionally invalid
solution is rejected for the expected reason.

