#!/usr/bin/env python3
"""Reproduce five findings against AGENTCRAFT v2 at the pinned commit.

Usage:  python3 run_all.py --agentcraft /path/to/agentcraft-checkout
The checkout must be https://github.com/violetwhaledev/agentcraft at
4cf8b6016d926a404681246f63fd0982f2cc6faa (a git checkout at any other commit is refused).
Only the official CLIs are executed (agentcraft_extract.py, render/agentcraft_card.py),
each in a throw-away HOME, with synthetic fixtures from ./fixtures. No network.
Exit 0 = every finding reproduced exactly as documented in README.md.
"""
import argparse, copy, itertools, json, os, shutil, subprocess, sys, tempfile

PIN = "4cf8b6016d926a404681246f63fd0982f2cc6faa"
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
PILLARS = ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]


def extract(ac, fixture):
    """Run the official extractor CLI on one synthetic session file."""
    home = tempfile.mkdtemp(prefix="ac_home_")
    try:
        proj = os.path.join(home, ".claude", "projects", "fixture")
        os.makedirs(proj)
        shutil.copy(os.path.join(FIX, fixture), os.path.join(proj, "s0000000001.jsonl"))
        env = dict(os.environ, HOME=home, USERPROFILE=home)
        out = subprocess.run([sys.executable, "-I", os.path.join(ac, "agentcraft_extract.py"),
                              "--project=fixture", "--max-sessions", "0", "--max-excerpts", "0",
                              "--out", "-"], capture_output=True, text=True, env=env, timeout=120)
        if out.returncode != 0:
            raise SystemExit(f"extractor failed on {fixture}: {out.stderr[-500:]}")
        return json.loads(out.stdout)
    finally:
        shutil.rmtree(home, ignore_errors=True)


def validate(ac, report):
    """Run the official renderer validator; return (exit_code, last stderr/stdout line)."""
    d = tempfile.mkdtemp(prefix="ac_rep_")
    try:
        p = os.path.join(d, "r.agentcraft.json")
        json.dump(report, open(p, "w"))
        out = subprocess.run([sys.executable, "-I", os.path.join(ac, "render", "agentcraft_card.py"),
                              "--report", p, "--summary-only"], capture_output=True, text=True, timeout=120)
        msg = (out.stderr.strip() or out.stdout.strip()).splitlines()
        return out.returncode, (msg[0] if out.returncode else msg[1] if len(msg) > 1 else msg[0])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def sub(a, d, m, cap="message"):
    return {"score": 100 if m == 0 else round(100 * (a + d) / (a + d + m)), "measurement_status": "measured",
            "capability": cap, "eligible": a + d + m, "applied": a, "declined": d, "missed": m,
            "verified_outcome": a, "limitations": None,
            "evidence": [{"session": "synthetic", "turn": 1, "note": "synthetic"}]}


def ce1_report(ac, rollup):
    """Smallest honest window: 3 episodes; in every pillar sub-signal A applied in all 3,
    sub-signal B correctly declined in all 3. Both are legal partitions (eligible == 3)."""
    r = json.load(open(os.path.join(ac, "examples", "sample-report-v2.agentcraft.json")))
    r = copy.deepcopy(r)
    r["coverage"].update(sessions=1, episodes=3, task_episodes=3)
    A, B = sub(3, 0, 0), sub(0, 3, 0)
    for k in PILLARS:
        p = r["pillars"][k]
        p.update(score=100, eligible=True, measurement_status="measured", limitations=None)
        p["sub_signals"] = {"sub_a": copy.deepcopy(A), "sub_b": copy.deepcopy(B)}
        if rollup == "sum":      # SKILL 4a: roll-up = sum over measured sub-signals
            p["partition"] = {"eligible": 6, "applied": 3, "declined": 3, "missed": 0, "verified_outcome": 3}
        elif rollup == "capped": # forced under the ceiling: breaks containment instead
            p["partition"] = {"eligible": 3, "applied": 3, "declined": 0, "missed": 0, "verified_outcome": 3}
    r["overall"] = {"score": 100, "tier": "diamond"}
    r["coaching"] = []
    r["trend"] = [{"week": "2026-W36", "overall": 100, "P6": 100, "P7": 100}]
    return r


def exhaustive_no_rollup(E=3):
    """Prove there is no pillar roll-up with eligible <= E that contains both sub-signals."""
    ok = []
    for a, d, m in itertools.product(range(E + 1), repeat=3):
        e = a + d + m
        if e <= E and a >= 3 and d >= 3 and m >= 0:
            ok.append((e, a, d, m))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agentcraft", required=True)
    ac = os.path.abspath(ap.parse_args().agentcraft)
    lines, failures = [], 0

    def check(cid, label, got, want):
        nonlocal failures
        ok = got == want
        failures += 0 if ok else 1
        lines.append(f"[{cid}] {'REPRODUCED' if ok else 'NOT REPRODUCED'}  {label}: got {got!r}, documented {want!r}")

    if os.path.isdir(os.path.join(ac, ".git")):
        head = subprocess.run(["git", "-C", ac, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        lines.append(f"agentcraft HEAD {head} ({'pinned' if head == PIN else 'NOT the pinned commit'})")
        if head != PIN:
            print("\n".join(lines)); print(f"refusing to run: check out {PIN} first"); return 2
    else:
        lines.append("agentcraft checkout without .git: commit not checked")

    # CE1 -- validator invariants 9 (containment) and 11 (episode ceiling) are jointly unsatisfiable
    check("CE1", "roll-ups with eligible<=3 containing both sub-signals (exhaustive)", exhaustive_no_rollup(), [])
    code, msg = validate(ac, ce1_report(ac, "sum"))
    check("CE1", "official validator, sum roll-up: exit code", code, 2)
    check("CE1", "official validator, sum roll-up: message", msg, "error: invalid report: P1: pillar eligible 6 exceeds coverage.task_episodes 3")
    code, msg = validate(ac, ce1_report(ac, "capped"))
    check("CE1", "official validator, roll-up forced under ceiling: exit code", code, 2)
    check("CE1", "official validator, roll-up forced under ceiling: message", msg, "error: invalid report: P1.sub_b: containment broken — declined 3 exceeds pillar declined 0")
    r = ce1_report(ac, "sum"); r["coverage"].pop("task_episodes"); r["coverage"].pop("episodes")
    code, msg = validate(ac, r)
    check("CE1", "same report without an episode count (ceiling skipped): exit code", code, 0)

    # CE2 -- a context-compaction summary is counted as a real user prompt
    o = extract(ac, "ce2_compaction_summary.jsonl")
    check("CE2", "real_prompts (1 typed prompt + 1 compaction summary)", o["aggregate_counts"]["real_prompts"], 2)
    check("CE2", "task_episodes (one task)", o["coverage"]["task_episodes"], 2)
    check("CE2", "read_before_edit (file was Read before the compaction, edited after)", o["aggregate_counts"]["read_before_edit"], 0)
    check("CE2", "inspect_before_edit partition", o["episode_partitions"]["inspect_before_edit"],
          {"eligible": 1, "applied": 0, "missed": 1, "declined": 0, "capability": "mutation"})

    # CE3 -- decomposition partition violates eligible == applied + declined + missed
    o = extract(ac, "ce3a_decomposition_no_agent.jsonl")
    dp = o["episode_partitions"]["decomposition"]
    check("CE3", "decomposition, TaskCreate without Agent", dp, {"eligible": 0, "applied": 1, "missed": 0, "declined": 0, "capability": "delegation"})
    o = extract(ac, "ce3b_decomposition_two_episodes.jsonl")
    dp = o["episode_partitions"]["decomposition"]
    check("CE3", "decomposition, two episodes", dp, {"eligible": 1, "applied": 2, "missed": 0, "declined": 0, "capability": "delegation"})

    # CE4 -- inspection and edits done through the shell are invisible
    o = extract(ac, "ce4_shell_inspection.jsonl")
    ag = o["aggregate_counts"]
    check("CE4", "edits counted (one Edit tool call + one in-place shell edit)", ag["edits"], 1)
    check("CE4", "read_before_edit (b.py was grep'd and printed before the Edit)", ag["read_before_edit"], 0)

    # CE5 -- creating a brand-new file is scored as an edit without inspection
    o = extract(ac, "ce5_new_file_write.jsonl")
    check("CE5", "inspect_before_edit partition for a new-file Write", o["episode_partitions"]["inspect_before_edit"],
          {"eligible": 1, "applied": 0, "missed": 1, "declined": 0, "capability": "mutation"})

    print("\n".join(lines))
    print(f"\n{'ALL FINDINGS REPRODUCED' if failures == 0 else str(failures) + ' CHECK(S) DID NOT REPRODUCE'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
