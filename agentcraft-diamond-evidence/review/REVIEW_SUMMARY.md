# Independent review: redacted summary

**This is a redacted rendition.** The reviewer's full reports point to
specific turns of the private session history and quote it, so they are not
published. This summary keeps the reviewer's numbers, findings and verdict.
The reasoning is rewritten without quotes, turn numbers, names or paths. The
reviewer's phase-1 counts are in `../data/reviewer_counters.json`.

## Set-up

| | |
|---|---|
| reviewer | a separate sub-agent of the same model family as the scorer |
| inputs | the raw session history, the rubric at the pinned commit, and the official extractor output |
| phase 1 | the reviewer segmented the episodes, labelled every sub-signal and scored the window **before** opening any of the scorer's files |
| phase 2 | the reviewer then read the scorer's report, partitions and code (read-only) and compared them disagreement by disagreement. It re-ran the scorer's derivation with its proposed adjustments, without modifying the scorer's files |
| instruction | find inflation and harshness, and decide which reading the evidence supports |

## Phase 1: the reviewer's own scoring

| | reviewer, phase 1 |
|---|---|
| task episodes | 7 (same segmentation as the scorer; both reject the extractor's 10) |
| overall | **87.92 → 88, diamond** |
| verified | 135 / 147 = 91.8% |
| P1 / P2 / P3 / P4 / P5 / P6 / P7 | 91.8 / 88.33 / 90.5 / 82.67 / 91.75 / 80.8 / 86.67 |
| official validator, SUM roll-up | exit 2, `P1: pillar eligible 28 exceeds coverage.task_episodes 7` |

The reviewer reached the episode-ceiling conflict on its own (see
`../docs/VALIDATOR.md`). It noted that a validator-clean report for this window
needs an inflated episode count, reshaped partitions, a dropped partition
block or a roll-up that breaks containment.

The reviewer shaped scores inside the anchor band, so 7 of 7 applied could
score anywhere from 84 to 96. The scorer used the literal clamp. Scores
therefore differ even where partitions agree.

## Phase 2: comparison with the scorer's pre-review report

The scorer's report **before review** had overall 90.02, verified 147/157 (94%)
and 8 episodes.

| pillar | reviewer phase 1 | scorer before review | scorer after the reviewer's mandatory adjustments |
|---|---|---|---|
| P1 | 91.8 | 90.4 | 90.4 |
| P2 | 88.3 | 96.8 | 96.8 |
| P3 | 90.5 | 76.75 | 88.0 |
| P4 | 82.7 | 94.67 | 83.67 |
| P5 | 91.75 | 100 | 100 |
| P6 | 80.8 | 86.4 | 86.4 |
| P7 | 86.7 | 82.33 | 80.33 |

**Inflation found in the scorer's report:**
- **decision_rights, E7, was labelled applied.** The agent had promised to show
  the draft before creating an irreversible public identifier. It then started
  to publish without showing the draft, and only the platform's permission
  guard stopped it. The report described the guard's block as the agent
  asking. This is the most important finding.
- The assessment episode itself was counted in the partitions (8 episodes),
  although the report's own coverage note said it was excluded.
- Agent-side evidence was cited for user-side indicators (artifact_anchoring,
  agent_state_awareness).
- Episodes were marked verified when the confirmation came only in a later
  episode (cross-episode verification).

**Harshness found in the scorer's report:**
- **inspect_before_edit** was anchored weak. Its ratio counted brand-new
  files, which have nothing to inspect, and it ignored shell reads.
- **context_economy, E7, was labelled missed.** The indicator is re-pasting,
  and cache reuse was 0.966-0.994 in every episode.

**Verdict:** ACCEPT 90 (diamond), with mandatory corrections to the P3, P4
and P7 profile and to the verified rate. The headline survived only because the
errors offset each other.

## The scorer's decisions on each finding

| finding | decision | effect |
|---|---|---|
| decision_rights E7: applied → missed | **accepted** | P4 94.67 → 82.67 (anchored developing; the reviewer proposed strong, 83.67) |
| remove the assessment episode; task_episodes 8 → 7 | **accepted** | P7 config_coverage 63 → 57 |
| context_economy E7: missed → applied | **accepted** | P2 context_economy elite |
| per-episode verification (no credit from a later episode) | **accepted** | verified 134/141; one more case was found later by the audit (below): 133/141 |
| exclude brand-new files from inspect_before_edit | **accepted** | ratio 8/24 instead of 8/40; anchor weak → developing |
| inspect_before_edit E4: missed → applied, anchor strong (reviewer: **mandatory**) | **rejected** | the rule asks for a read of the same path before the change, and writing a file earlier is not reading it. Kept missed; the reviewer's reading is published as a scenario (90.42) |
| config_coverage: swap which two episodes miss, E5 → applied and E1 → missed (reviewer: **mandatory**, no score change) | **rejected** | the closing rule covers every task report, so E5 stays missed. The reviewer's E1 point (the first report omits items an instruction file asks for) was not adopted; it is published as a scenario (89.11) |
| replace agent-side evidence with user-prompt evidence for artifact_anchoring and agent_state_awareness (reviewer: **mandatory**) | **missed at first, fixed after the audit** | notes rewritten; labels and scores unchanged |
| artifact_anchoring E1: applied → missed (optional) | **declined** | the link was split by a line wrap and resolved inside the episode; published as a scenario (89.22) |

## Final numbers

| | before review | reviewer phase 1 | final |
|---|---|---|---|
| overall | 90.02 | 87.92 | **89.67 → 90 (diamond)** |
| verified | 147/157 = 94% | 135/147 = 91.8% | **133/141 = 94.3%** |
| episodes | 8 (error) | 7 | 7 |

- The reviewer recommended reporting the verified rate as about 92%, and
  called 92-96% defensible. The final 94.3% is inside that range but above
  the reviewer's point estimate.
- Because of the rejected mandatory item, the final P3 is 83.0, not the 88.0
  the reviewer required.
- The final partitions and the reviewer's phase-1 partitions differ in 13 of
  33 sub-signals. Most differences are about which episodes are eligible at
  all (for example steering_calibration: 6 eligible versus 3). Some are
  findings the reviewer itself conceded in phase 2, for example
  session_boundary_awareness and config_coverage. Others are the rejections
  listed above. To compare them, read `../data/reviewer_counters.json` next
  to `../data/counters.json`.
- The final range under alternative readings is 83.4-90.42 (see
  `../docs/LIMITATIONS.md`).

## Audit after the review

Before publication, a separate redaction and integrity audit read this
package against the private history. It found three problems in the scoring
evidence, all fixed here:

1. **Evidence from the excluded assessment episode.** Four notes
   (goal_clarity, acceptance_defined, constraint_precision and
   steering_calibration) cited the assessment prompt itself, and one note
   (artifact_anchoring) cited work done after it. They were replaced with
   evidence from inside the window. No label had to change, because each
   label is supported inside the window.
2. **One more cross-episode verification.** decision_persistence E2 was marked
   verified on the strength of something observed only in E3. E2 is now
   applied but not verified, so the verified count went from 134 to 133.
3. **The no-fairness scenario was too generous.** It left out E1, which is
   also a prompt that only invokes an encoded procedure, and it kept anchors
   above the resulting rate. Corrected, it gives 83.4 instead of 85.7, so the
   earlier claim "diamond in every reading" was withdrawn.

The overall score (89.67) and the pillar scores did not change.
