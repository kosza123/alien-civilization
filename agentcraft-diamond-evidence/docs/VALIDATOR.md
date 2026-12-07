# The official validator does not pass

**Status: FAILED (exit 2).** The report built from these counters does not pass
the official AGENTCRAFT v2 validator at the pinned commit. This was not
worked around.

## What was run

```
python3 tools/recompute.py --agentcraft /path/to/agentcraft   # checkout at 4cf8b60
```

This writes `data/agentcraft-report.public.json` and passes it to
`render/agentcraft_card.py --report <file> --summary-only`:

```
official validator: exit 2: error: invalid report: P1: pillar eligible 28 exceeds coverage.task_episodes 7
```

## Why it fails

- The assessment window has 7 task episodes.
- SKILL.md §4d step 3 defines the pillar roll-up as the **sum** over measured
  sub-signals. In P1 that is 7 + 7 + 7 + 7 = 28.
- Invariant 11 (SPEC.md §7) requires the pillar `eligible` to be at most
  `task_episodes`, which is 7.

Choosing a different roll-up does not help. Invariant 9 (containment) requires
the pillar roll-up to be at least every sub-signal component by component. In
P1, goal_clarity has 7 applied and problem_framing has 4 declined, so any
containing roll-up needs eligible ≥ 7 + 4 + 0 = 11 > 7.

`tools/recompute.py` prints this bound for every pillar:

| pillar | SUM roll-up | smallest containing roll-up | episodes |
|---|---|---|---|
| P1 | 28 | 11 | 7 |
| P2 | 34 | 8 | 7 |
| P3 | 19 | 9 | 7 |
| P4 | 14 | 10 | 7 |
| P5 | 27 | 10 | 7 |
| P6 | 26 | 11 | 7 |
| P7 | 21 | 10 | 7 |

Every pillar is unsatisfiable. A minimal synthetic reproduction with 3
episodes is `counterexamples/` CE1.

## What was deliberately not done

A validator-clean card for this window could be produced in any of these ways:
- raise `task_episodes` above the real count;
- reshape or suppress partitions;
- drop the pillar `partition` block;
- use a roll-up that breaks containment.

Each of these would misrepresent the data, so none was used.

## Diagnostic run (not a deliverable)

`recompute.py` also validates a copy with the episode count removed, which makes
the validator skip the ceiling check. That copy passes:

```
diagnostic (episode count removed, ceiling skipped): exit 0: AGENTCRAFT - Not a verdict — a coach.  (schema v2)
```

This shows that the report passes every other check the validator makes:
partition, verified ≤ applied, containment, measurement status, and a valid
tier name. The diagnostic copy is not
the result and is not published as a card.

## Independent confirmation

The independent reviewer built its own partitions without seeing the
scorer's. It got the same failure with the SUM roll-up
(`P1: pillar eligible 28 exceeds coverage.task_episodes 7`). It concluded that
this is a conflict between the rules, not evidence of misconduct.
