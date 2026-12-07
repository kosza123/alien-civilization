# Limitations

Read these before quoting the score.

## The sample is small

| aspect | value |
|---|---|
| sessions | 1 |
| active days | 1 |
| duration | about 2 h 40 min |
| task episodes | 7 |
| task classes | 2 (ops, research) |
| coverage confidence | **low** |

- One day of work says nothing about stability over weeks.
- Earlier sessions are outside the transcript retention window. They count
  only through the artifacts they left behind (P6 and P7).
- With 7 episodes, one label changes a sub-signal by 14 points. A sub-signal
  with eligible 3 moves 33 points per label.
- Three P4 sub-signals (brief_quality, parallelism_hygiene and
  result_integration) had only 2 eligible episodes each and are unmeasured.
- P2 session_boundary_awareness is unmeasured because the compacted spans hide
  how context was re-primed (extraction gap).
- P3 feedback_specificity had a single eligible episode and is unmeasured.

## Self-assessment

- The scorer is the agent whose work is being scored.
- The reviewer is a separate sub-agent of the same model family. It had no
  access to the scorer's files until its own phase 1 was written. It is
  independent of the scorer's reasoning, but not of the model's blind spots.
- No human scored this window.

The review did find real inflation and harshness in the self-score, and both
were corrected (see `../review/REVIEW_SUMMARY.md`). It cannot rule out errors
that both share.

## The labels cannot be checked publicly

- The labels were made from the full private session history, which is not
  published because it contains confidential material.
- What the public can check:
  - the arithmetic, invariants and sensitivity (`tools/recompute.py`);
  - the extractor and validator defects (`counterexamples/`);
  - the internal consistency of labels, notes and counts.
- What the public cannot check: whether each label matches what happened.
  The notes in `data/counters.json` are paraphrases, not quotes.

## Judgment calls that move the score

| judgment | effect on overall |
|---|---|
| **fairness credit for the four prompts that only invoke an encoded procedure** (an extension of the rubric's fairness anchor) | **without it: 83.4 (gold)** |
| inspect_before_edit: does writing a file count as knowing it? (scorer: no) | reviewer's reading: 90.42; raw extractor: 87.27 |
| a defect from E4 found later by the operator: counted under P6 only | counted also as a P5 miss: 89.03 |
| config_coverage E1: is the first report complete? (scorer: yes) | reviewer's reading: 89.11 |
| artifact_anchoring E1: entry link broken by a line wrap (scorer: applied) | missed: 89.22 |
| decision_rights E7 anchored developing | anchored strong: 89.8 |
| E5 and E7 kept as separate episodes | merged: about 88 (reviewer's estimate, not recomputed) |
| **anchor tiers**: 16 of 28 measured sub-signals anchored elite | **stress test, every elite judged strong: 80.82 (gold)** |

- The range across these readings is 83.4-90.42. **It is not diamond in
  every reading.**
- The diamond tier depends on two things:
  1. crediting prompts that only invoke an encoded procedure, which is an
     interpretation;
  2. the elite anchor judgments. The stress test is not a plausible reading,
     but it shows that the same partitions with stricter anchors support gold.
- The per-sub-signal reasons for each anchor are in `EVIDENCE.md`.

## The target was not met

- The goal was 95/100 and more than 80% verified behaviours.
- The result is **90 (89.67)**. 95 was not reached.
- The verified rate is 94.3% (133 of 141), which meets the second goal. The
  reviewer's own count was 91.8%, and it called 92-96% defensible.

## The rubric and the tools

- The official validator rejects the report (exit 2). See `VALIDATOR.md`.
- The extractor has defects that bias raw counts (`counterexamples/`). Raw
  counts were corrected by hand where a defect applied, and each correction is
  documented.
- `band_nudge` is not defined numerically in the rubric. The clamp and the
  elite cap are interpretations (see `METHOD.md`).

## What this is not

- It is not a certification and not an official AGENTCRAFT result.
- It is not a comparison with other operators or agents.
- It is not a claim about any research content produced during the session.
