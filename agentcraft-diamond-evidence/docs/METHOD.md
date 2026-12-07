# Method

## Rubric

AGENTCRAFT v2, Lens A (operator + agent pair), at commit
`4cf8b6016d926a404681246f63fd0982f2cc6faa` of
https://github.com/violetwhaledev/agentcraft. The original criteria and
weights were kept:

| P1 | P2 | P3 | P4 | P5 | P6 | P7 |
|---|---|---|---|---|---|---|
| .16 | .16 | .15 | .13 | .16 | .12 | .12 |

- Tier bands: diamond ≥ 85, gold ≥ 75, silver ≥ 65.
- The AGENTCRAFT skill was **not installed**. The rubric was read from the
  pinned repository, and its extractor and validator were run from a separate
  checkout.

## Window

- One working session on 2026-12-07, about 2 h 40 min.
- The window ends at the assessment prompt, with about five minutes after it
  kept for the tail of the last task (approval, public readback, archive).
- The assessment episode itself is excluded.
- Earlier sessions are outside the transcript retention window. Their
  artifacts (instruction files, state index, tests) are read only as evidence
  for P6 and P7.
- The scope was not chosen to improve the result. It is the full available
  history.

## Episodes

A task episode starts at a real, task-initiating user turn (SPEC.md §1c). The
official extractor reports 10 episodes. The assessment uses 7:

- Two "prompts" are context-compaction summaries, not user turns (see
  counterexample CE2).
- One is the assessment prompt, which is excluded.

That leaves 7. The extractor never counted the approval turn or the short nudge
inside running tasks as prompts. The assessment does not count them as new
episodes either.

**Judgment call: E5 and E7 are separate episodes.** E5 ended with a request for
a missing input. E7 began when the operator supplied it, and it continues the
same objective. The reviewer estimated that merging them would lower
decision_rights to about 62 and the overall score to about 88. That estimate is
not recomputed here.

`data/extractor_output.sanitized.json` maps each extractor episode to an
assessment episode.

## Labelling

For every sub-signal and every episode where the behaviour could apply, the
episode is labelled:

| label | meaning |
|---|---|
| a, applied | the behaviour happened |
| d, declined | correctly not done; counts as credit |
| m, missed | should have happened and did not |

- **Verified** means an applied episode whose outcome was confirmed by an
  independent channel inside the window. Examples: tests in a separate copy,
  a re-run verifier, a public readback, a delegated review that was itself
  re-checked.
- An outcome confirmed only in a later episode does not verify the earlier
  one.

The labels were made from the full private history. `data/counters.json`
publishes the labels and anonymized reasons, and `docs/EVIDENCE.md` renders
them per criterion.

## Score derivation

These rules follow SKILL.md §4a, §4b and §4d, and SPEC.md §1c.

**Per sub-signal:**
- `eligible = applied + declined + missed`.
- The sub-signal is measured only if eligible ≥ 3. Otherwise it is unmeasured,
  with a limitation code.
- `base = round_half_up(100 · (applied + declined) / eligible)`.
- `score = base`, clamped into the band of the observed anchor tier: weak 0-39,
  developing 40-64, strong 65-84, elite 85-100.
- An elite score is capped at 84 when verified/applied < 0.5. This cap never
  triggers here.

**Per pillar:**
- The score is the mean of the measured sub-signal scores.
- In P1, acceptance_defined has weight 2. The rubric says only "weighted toward
  acceptance_defined"; the factor 2 is an interpretation.
- The pillar partition is the sum over measured sub-signals.

**Overall:**
- `overall = Σ weight · pillar`, using unrounded pillar scores (89.67). With
  the integer pillar scores the card shows, it is 89.56. Both round to 90.
- `verified rate = Σ verified / Σ applied` over the measured sub-signals.

Two judgment rules were applied:
- **Fairness rule (an extension).** The "fairness anchor" in SKILL.md §3
  credits a discipline encoded in files "even if they did not re-type it in each prompt".
  This package extends that credit to P1. A prompt that only invokes an
  encoded, versioned procedure is credited for the goal, acceptance and
  constraints that the procedure defines. Four prompts were credited this way:
  one pointer to the entry procedure (E1) and three one-word aliases (E2, E3,
  E6). Without this credit the score is 83.4, which is gold (see the
  sensitivity table).
- **Credit-positive rule** (SPEC.md §3, SKILL.md §4a). A correctly declined
  action counts toward the score.

`tools/recompute.py` implements exactly this procedure and reproduces the
published numbers from `data/counters.json`.

### Where the rubric is not numeric

SKILL.md §4a writes the derivation as
`score = band_nudge(base, anchor_tier, verified_outcome, applied)` and says
that the nudge is onto the observed anchor tier, "so a rate and an anchor can't
disagree". It does not define `band_nudge` numerically. This package uses the
following operationalization. These are interpretations, not text from the
rubric:

| step | the rubric says | this package uses |
|---|---|---|
| band nudge | nudge onto the observed anchor tier; SPEC.md §1c: "clamp/shape" | **clamp** `base` into the band of the anchor tier |
| elite cap | an inflated elite can be capped "when applied were never independently checked" | cap at 84 when verified/applied < 0.5 |
| rounding | `round(...)` | half-up rounding (Python's `round` rounds half to even) |
| anchor tier | taken from the §4d catalog | a judgment by the scorer, per sub-signal |

**The anchor tier is the largest judgment lever.** With the clamp, a
sub-signal with a perfect partition scores 100 when its anchor is elite and 84
when it is strong. 16 of the 28 measured sub-signals are anchored elite. The
stress test in `LIMITATIONS.md` shows what happens without them.

The independent reviewer used a different reading of the nudge. It shaped
scores inside the band, for example 7/7 applied gave 84-96. That is why its
scores are not directly comparable with the scorer's, although the two
partitions are.

## Sensitivity

`tools/recompute.py` computes seven alternative readings. Each changes one
contested judgment:

| scenario | overall |
|---|---|
| no fairness credit for the four encoded-procedure prompts (E1, E2, E3, E6); anchors follow the resulting rate | **83.4 (gold)** |
| raw extractor reading of inspect_before_edit (0 of 3) | 87.27 |
| the defect that escaped E4 review counted as a P5 miss | 89.03 |
| config_coverage E1 also missed (reviewer's point) | 89.11 |
| artifact_anchoring E1 missed (reviewer's optional point) | 89.22 |
| decision_rights anchored strong instead of developing | 89.8 |
| reviewer's reading of inspect_before_edit (E4 applied, strong) | 90.42 |

- The range is 83.4-90.42. Only the fairness scenario falls below diamond.
- A separate stress test, not a plausible reading, judges every elite anchor
  only strong. It gives 80.82.
- See `LIMITATIONS.md`.

## Descriptive metrics (not scored)

The public report carries `meta_metrics`, as the schema requires. They are
descriptive and do not enter the score:
- **Outcome rate 6/7.** E5 ended blocked by a missing input, which was resolved
  in E7.
- **Efficiency index 93.** It is computed as
  `mean(context_reuse, 1 - rework_ratio, min(1, 1/turns_per_outcome))`.
  Its inputs come from the private telemetry, so it cannot be recomputed
  from this package.

## Independent review

A separate reviewer, a sub-agent given only the raw inputs and the rules,
scored the same window before it saw the scorer's work. It then compared the
two scorings. See `review/REVIEW_SUMMARY.md`.
