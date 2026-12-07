# Reproducible counterexamples for AGENTCRAFT v2

All five findings are checked against the AGENTCRAFT repository pinned at commit
`4cf8b6016d926a404681246f63fd0982f2cc6faa` (MIT licence, not vendored here).
The fixtures are small, synthetic transcripts. They contain no real history.

```
git clone https://github.com/violetwhaledev/agentcraft
git -C agentcraft checkout 4cf8b6016d926a404681246f63fd0982f2cc6faa
python3 counterexamples/run_all.py --agentcraft ./agentcraft
```

`run_all.py` uses only the standard library. It refuses to run against a git
checkout at any other commit. It runs the official extractor (`agentcraft_extract.py`) inside a
temporary `HOME`, so nothing in your own `~/.claude` is read. It runs the
official validator (`render/agentcraft_card.py --summary-only`) on generated
reports. Every check compares the observed value with the documented value.
`RESULTS.txt` is the output of that run (exit code 0: all findings reproduced).

| id | kind | where (at the pinned commit) | one-line summary |
|---|---|---|---|
| CE1 | specification conflict | `skill/agentcraft-assess/SKILL.md` §4d step 3 (L555) and §4e (L849); SPEC.md §2d (L385, L395) and §7 schema invariants 9 and 11 (L806-L812); validator `render/agentcraft_card.py` L283-L356 | the SUM roll-up and the episode ceiling cannot both hold in a dense window |
| CE2 | extractor defect | `agentcraft_extract.py` L117 (`_is_real_user_turn`), L322-L330 | a context-compaction summary counts as a new user prompt and wipes the read memory |
| CE3 | extractor defect | `agentcraft_extract.py` L643-L697 | the `decomposition` partition can have applied > eligible |
| CE4 | measurement gap | `agentcraft_extract.py` L66-L68, L358-L380 | reads and edits done through the shell are invisible to `inspect_before_edit` |
| CE5 | rule ambiguity | `agentcraft_extract.py` L366-L380, L636-L637 (an episode with any edit is eligible) | creating a brand-new file counts as an edit made without inspection |

CE1 to CE3 make a report wrong or invalid on their own. CE4 and CE5 are
choices about what to measure. They push the raw count in one direction, so a
human assessor has to correct it, and the correction should be documented.

## CE1: the SUM roll-up conflicts with the episode ceiling

**Rules involved.**
- SKILL.md §4d step 3 says to "roll up the pillar partition (sum over measured
  sub-signals)".
- SPEC.md §2d requires component-wise containment: each sub-signal count is at
  most the pillar roll-up (invariant 1, schema invariant 9).
- The same section adds an episode ceiling: no pillar `eligible` exceeds
  `coverage.task_episodes` (invariant 5, schema invariant 11).
- SPEC.md §1c separately allows each sub-signal to be eligible in up to
  `task_episodes` episodes.

**Why they conflict.**
- Any roll-up that contains every sub-signal component-wise needs
  `eligible >= max(applied) + max(declined) + max(missed)`.
- The SUM roll-up is larger still.
- So when two sub-signals of one pillar split the same episodes differently,
  the containing roll-up can exceed the episode count. One example is a
  sub-signal applied in every episode next to another correctly declined in
  every episode. When that happens, no roll-up satisfies both invariants.

**Minimal case (3 episodes).** Every pillar has `sub_a` applied 3 of 3 and
`sub_b` declined 3 of 3. Both partitions are legal: eligible equals 3, which
equals `task_episodes`.

| check | result |
|---|---|
| exhaustive search over every pillar roll-up with eligible ≤ 3 | none contains both sub-signals |
| official validator, SUM roll-up | `error: invalid report: P1: pillar eligible 6 exceeds coverage.task_episodes 3`, exit 2 |
| official validator, roll-up forced under the ceiling | `error: invalid report: P1.sub_b: containment broken — declined 3 exceeds pillar declined 0`, exit 2 |
| same report with the episode count removed (the validator then skips the ceiling) | exit 0 |

The component-wise "max" variant that SPEC.md §7.2 (L643) also mentions gives
applied 3 + declined 3 = 6 here and fails the same way.

**Scope, stated narrowly.**
- The conflict appears when the sub-signals of one pillar, taken together, are
  eligible more often than there are episodes. That is typical of short, dense
  windows, where most behaviours are relevant in every episode.
- The official 47-episode sample (`examples/sample-report-v2.agentcraft.json`)
  passes because its sub-signals are sparse. Its largest pillar sum is 33.
- The 7-episode assessment in this package fails on all seven pillars: P1 has
  a sum of 28, and the smallest containing roll-up is 11. See
  `../docs/VALIDATOR.md`.

**Possible fixes for upstream to choose from.**
- Define the pillar roll-up per episode (union) instead of as a sum. This
  works only if component-wise containment (invariant 9) is relaxed as well,
  for example to eligible-only containment, because one episode can be
  applied for one sub-signal and declined for another.
- Drop invariant 11 at pillar level and keep it per sub-signal.
- Declare the SUM roll-up exempt from the ceiling.

## CE2: a compaction summary is treated as a real user prompt

**Fixture** `fixtures/ce2_compaction_summary.jsonl` has four records:
1. A typed user prompt.
2. `Read a.py`.
3. A context-compaction record. It is a `user` record carrying a long text and
   the flags `isCompactSummary: true` and `isVisibleInTranscriptOnly: true`.
   Its shape is modelled on how compaction records appear in real transcripts.
4. `Edit a.py`, then `pytest`.

`_is_real_user_turn` (L117) excludes meta records, caveats, command echoes and
tool results, but not compaction summaries. The extractor therefore:

| observed | value | correct value |
|---|---|---|
| `real_prompts` | 2 | 1 |
| `task_episodes` | 2 | 1 |
| `read_before_edit` | 0 | 1 |
| `inspect_before_edit` partition | eligible 1, applied 0, missed 1 | applied 1 |

The second error follows from the first. L330 resets `recently_read` at every
"real" user turn, so a file read before the compaction looks unread after it.
In a long session each compaction adds one phantom episode, which inflates
the episode denominator, and charges one false inspection miss.

**Suggested fix.** Treat `isCompactSummary` (and `isVisibleInTranscriptOnly`)
records as non-prompts, and do not reset the read memory on them.

## CE3: `decomposition` can report applied > eligible

At L643-L644 and L694-L697:
- `eligible` is the number of episodes that spawned a sub-agent.
- `applied` is the number of episodes that called `TaskCreate`.

The two are counted on different populations, so the partition identity
`eligible = applied + declined + missed` breaks.

| fixture | content | extractor output |
|---|---|---|
| `ce3a_decomposition_no_agent.jsonl` | one episode, two `TaskCreate`, no sub-agent | eligible 0, applied 1 |
| `ce3b_decomposition_two_episodes.jsonl` | episode 1: `TaskCreate` + sub-agent; episode 2: `TaskCreate` only | eligible 1, applied 2 |

**Suggested fix.** Count `applied` as the episodes that spawned a sub-agent
*and* used `TaskCreate`, or define eligibility independently of delegation.

## CE4: shell reads and shell edits are invisible

`READ_TOOLS = ("Read", "Grep", "Glob", "NotebookRead")` and
`EDIT_TOOLS = ("Edit", "Write", "NotebookEdit", "MultiEdit")` (L66-L68). A
`grep -n` or `sed -n` through the shell is not a read. A `sed -i` through the
shell is not an edit.

**Fixture** `fixtures/ce4_shell_inspection.jsonl`:
1. `grep -n` and `sed -n` print `b.py`.
2. `Edit b.py`.
3. `sed -i` changes `c.py`.

| observed | value | what happened |
|---|---|---|
| `edits` | 1 | 2 changes: one through the Edit tool, one in place through the shell |
| `read_before_edit` | 0 | `b.py` was inspected before the Edit |

For agents that work mostly through a shell, the raw `inspect_before_edit`
number says little about inspection. In the extractor's run over the assessed session, 272 of
352 tool uses were shell commands.

## CE5: a new file counts as an edit without inspection

**Fixture** `fixtures/ce5_new_file_write.jsonl`: `ls`, then `Write` of a new
file `d.py`. The extractor reports `inspect_before_edit` eligible 1, applied 0,
missed 1.

There is nothing to inspect before creating a file. Whether creation belongs
in this sub-signal at all is a rubric question. The extractor currently counts
it as a miss.

## What this package did with these findings

- **CE2.** The two compaction summaries were not counted as prompts. The
  assessment uses 7 task episodes; the extractor reports 10.
- **CE3.** The extractor's `decomposition` numbers were not used. The
  assessment labels the episodes by hand.
- **CE4 and CE5.** Shell reads count as inspection, brand-new files are
  excluded, and a write is not counted as a read. The raw extractor reading
  (0 of 3) is kept as a sensitivity scenario (overall 87.27). The reviewer's
  more generous reading is a scenario too (90.42).
- **CE1.** Not worked around. The validator failure is reported as it is. See
  `../docs/VALIDATOR.md`.
