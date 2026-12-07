#!/usr/bin/env python3
"""Recompute the DIAMOND score from the anonymized counters (stdlib only).

  python3 tools/recompute.py                      # scores, checks, sensitivity
  python3 tools/recompute.py --write-report       # also write data/agentcraft-report.public.json
  python3 tools/recompute.py --agentcraft PATH    # also run the official validator on that report

Scoring rule (AGENTCRAFT v2 SKILL 4a/4b, SPEC 1c):
  per sub-signal: eligible = applied + declined + missed; measured iff eligible >= 3;
  base = round_half_up(100 * (applied + declined) / eligible);
  score = base clamped into the band of the observed anchor tier
          (weak 0-39, developing 40-64, strong 65-84, elite 85-100);
          an 'elite' score is capped at 84 if verified/applied < 0.5 (never triggered here).
  pillar = mean of measured sub-signal scores (P1: acceptance_defined weighted 2).
  overall = sum(weight * pillar) over the 7 pillars (weights sum to 1).
  verified_rate = sum(verified) / sum(applied) over measured sub-signals.
"""
import argparse, copy, itertools, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECTED = {"overall": 89.67, "verified": 133, "applied": 141,
            "pillars": {"P1": 90, "P2": 100, "P3": 83, "P4": 83, "P5": 100, "P6": 86, "P7": 80}}
NAMES = {"P1": "Intent & Framing", "P2": "Context & Grounding", "P3": "Execution & Diagnosis",
         "P4": "Orchestration", "P5": "Verification", "P6": "Memory & Continuity", "P7": "System-Discipline"}


def half_up(x):
    return int(x + 0.5)


def score_sub(s, C):
    L = s["labels"]
    a = sum(v == "a" for v in L.values()); d = sum(v == "d" for v in L.values()); m = sum(v == "m" for v in L.values())
    V = [e for e in s["verified"] if L.get(e) == "a"]
    assert len(V) == len(s["verified"]), "verified must be a subset of applied"
    o = {"eligible": a + d + m, "applied": a, "declined": d, "missed": m, "verified_outcome": len(V)}
    if o["eligible"] >= C["measurement_threshold"] and not s.get("unmeasured_reason"):
        lo, hi = C["bands"][s["anchor"]]
        base = half_up(100 * (a + d) / o["eligible"])
        sc = min(max(base, lo), hi)
        if s["anchor"] == "elite" and a and len(V) / a < 0.5:
            sc = min(sc, 84)
        o.update(score=sc, base=base, measured=True)
    else:
        o.update(score=None, measured=False,
                 limitations=s.get("unmeasured_reason") or ("no-opportunity" if o["eligible"] == 0 else "below-threshold"))
    return o


def compute(C):
    res, overall = {}, 0.0
    for pk in C["weights"]:
        subs = {k: v for k, v in C["sub_signals"].items() if v["pillar"] == pk}
        so = {k: score_sub(v, C) for k, v in subs.items()}
        meas = {k: v for k, v in so.items() if v["measured"]}
        w = (lambda k: C["p1_weights"].get(k, 1)) if pk == "P1" else (lambda k: 1)
        ps = sum(v["score"] * w(k) for k, v in meas.items()) / sum(w(k) for k in meas)
        res[pk] = {"score_exact": round(ps, 2), "score": half_up(ps), "sub_signals": so,
                   "partition_sum": {c: sum(v[c] for v in meas.values()) for c in
                                     ["eligible", "applied", "declined", "missed", "verified_outcome"]}}
        overall += C["weights"][pk] * ps
    meas_all = [v for p in res.values() for v in p["sub_signals"].values() if v["measured"]]
    ver, app = sum(v["verified_outcome"] for v in meas_all), sum(v["applied"] for v in meas_all)
    return res, round(overall, 2), ver, app


def anchor_of_rate(s, C):
    L = s["labels"].values(); e = len(s["labels"])
    rate = half_up(100 * sum(v in "ad" for v in L) / e)
    return next(k for k, (lo, hi) in C["bands"].items() if lo <= rate <= hi)


def min_containing_rollup(res, pk):
    """Smallest pillar roll-up eligible that contains every measured sub-signal component-wise."""
    meas = [v for v in res[pk]["sub_signals"].values() if v["measured"]]
    return max(v["applied"] for v in meas) + max(v["declined"] for v in meas) + max(v["missed"] for v in meas)


def scenarios(C):
    def run(mut):
        c = copy.deepcopy(C); mut(c["sub_signals"]); return compute(c)[1]
    S = {}
    def raw_inspect(s):  # raw extractor reading: 0 of 3 edit episodes inspected
        s["inspect_before_edit"].update(labels={"E4": "m", "E5": "m", "E7": "m"}, verified=[], anchor="weak")
    S["raw_extractor_inspect_before_edit_0_of_3"] = run(raw_inspect)
    def no_fair(s):      # no fairness credit for the 4 prompts that only invoke an encoded procedure (E1 pointer, E2/E3/E6 aliases)
        for k in ("goal_clarity", "acceptance_defined", "constraint_precision"):
            for e in ("E1", "E2", "E3", "E6"):
                s[k]["labels"][e] = "m"
            s[k]["verified"] = [x for x in s[k]["verified"] if x not in ("E1", "E2", "E3", "E6")]
            s[k]["anchor"] = anchor_of_rate(s[k], C)   # anchor follows the resulting rate (3/7 -> developing)
    S["no_fairness_credit_for_encoded_procedure_prompts_E1_E2_E3_E6"] = run(no_fair)
    def reviewer_inspect(s):  # reviewer's reading: writing a file counts as knowing it
        s["inspect_before_edit"]["labels"]["E4"] = "a"; s["inspect_before_edit"]["anchor"] = "strong"
    S["reviewer_reading_inspect_E4_applied_strong"] = run(reviewer_inspect)
    def escaped(s):      # count the defect that escaped E4 review as a verification miss
        s["independent_channel"]["labels"]["E4"] = "m"; s["independent_channel"]["verified"].remove("E4")
        s["independent_channel"]["anchor"] = "strong"
    S["escaped_E4_defect_counted_as_P5_miss"] = run(escaped)
    def dr_strong(s):
        s["decision_rights"]["anchor"] = "strong"
    S["decision_rights_anchor_strong_67"] = run(dr_strong)
    def cc_e1(s):        # reviewer: E1's first report omits items an instruction file asks for
        s["config_coverage"]["labels"]["E1"] = "m"; s["config_coverage"]["verified"].remove("E1")
    S["config_coverage_E1_also_missed"] = run(cc_e1)
    def aa_e1(s):        # reviewer's optional point: E1 entry link broken by a line wrap
        s["artifact_anchoring"]["labels"]["E1"] = "m"; s["artifact_anchoring"]["verified"].remove("E1")
    S["artifact_anchoring_E1_missed"] = run(aa_e1)
    S["baseline"] = compute(C)[1]
    S["range"] = [min(S.values()), max(S.values())]
    def stress(s):       # stress test, NOT a plausible reading: every 'elite' anchor judged only 'strong'
        for v in s.values():
            if v["anchor"] == "elite":
                v["anchor"] = "strong"
    S["stress_test_every_elite_anchor_judged_strong_outside_range"] = run(stress)
    return S


def coach(pk, p):
    """Coaching entry for a pillar below target: its lowest measured sub-signal."""
    k, v = min(((k, v) for k, v in p["sub_signals"].items() if v["measurement_status"] == "measured"), key=lambda kv: kv[1]["score"])
    notes = [e["note"] for e in v["evidence"]]
    if v["missed"]:
        weak = next((n for n in notes if "missed" in n), f"{v['missed']} missed episode(s)")
    else:
        weak = f"no missed episode; the score is capped by the anchor tier judged for this sub-signal ({v['score']})"
    return {"pillar": pk, "sub_signal": k, "title": f"Raise {k} (score {v['score']})", "weak": weak,
            "why": "lowest measured sub-signal in this pillar", "how": "turn each missed episode into applied; see docs/EVIDENCE.md",
            "example": "", "evidence_excerpt": weak, "retest_tip": "relabel in data/counters.json and re-run tools/recompute.py"}


def public_report(C, res, overall, ver, app, S):
    pillars = {}
    for pk, p in res.items():
        subs = {}
        for k, v in p["sub_signals"].items():
            s = C["sub_signals"][k]
            subs[k] = {"score": v["score"], "measurement_status": "measured" if v["measured"] else "unmeasured",
                       "capability": s["capability"], **{c: v[c] for c in ["eligible", "applied", "declined", "missed", "verified_outcome"]},
                       "limitations": None if v["measured"] else v["limitations"],
                       "evidence": [{"session": "anon", "turn": 0, "note": n} for n in s["notes"]]}
        pillars[pk] = {"name": NAMES[pk], "eligible": True, "score": p["score"], "measurement_status": "measured",
                       "limitations": None, "moat": pk in ("P6", "P7"), "partition": p["partition_sum"],
                       "evidence": [subs[k]["evidence"][0] for k in subs if subs[k]["measurement_status"] == "measured"][:3],
                       "sub_signals": subs}
    below = [pk for pk in pillars if pillars[pk]["score"] < 95]
    return {"agentcraft_version": "2", "brand": "AGENTCRAFT", "generated_at": "2026-12-07",
            "subject": {"label": "operator+agent pair (anonymized)", "repo_path": None},
            "coverage": {"sessions": 1, "episodes": 7, "task_episodes": 7, "distinct_active_days": 1, "task_classes_covered": 2,
                         "window": {"from": "2026-12-07", "to": "2026-12-07"}, "confidence": "low", "sub_sampled": False},
            "meta_metrics": {"outcome_rate": {"pct": 86, "completed": 6, "attempted": 7,
                                              "note": "E5 ended blocked by a missing input (resolved in E7); descriptive, not part of the score"},
                             "efficiency": {"index": 93, "turns_per_outcome": 1.17, "rework_ratio": 0.07, "context_reuse": 0.99,
                                            "note": "index = mean(context_reuse, 1 - rework_ratio, min(1, 1/turns_per_outcome)); inputs measured on the private telemetry, not recomputable here; descriptive, not part of the score"},
                             "verified_rate": {"pct": round(100 * ver / app), "verified": ver, "applied": app},
                             "coverage_ref": "see coverage block"},
            "weights": C["weights"], "measurement_status": {"overall": "measured", "note": "compaction partial"},
            "capability_gating": {"observable": ["message", "retrieval", "mutation", "verification", "delegation", "configuration"],
                                  "partial": ["attachment", "compaction", "branch"], "gated_out": []},
            "pillars": pillars, "overall": {"score": half_up(overall), "tier": "diamond" if overall >= 85 else "gold",
                                            "score_exact": overall, "sensitivity": S},
            "coaching": [coach(pk, pillars[pk]) for pk in below],
            "trend": [{"week": "2026-W50", "overall": half_up(overall), "P6": pillars["P6"]["score"], "P7": pillars["P7"]["score"]}],
            "config": {"target": 95, "tier_bands": {"diamond": 85, "gold": 75, "silver": 65}, "credit_positive": True,
                       "fairness_rule": True, "measurement_threshold": 3}}


def validate(ac, report):
    d = tempfile.mkdtemp(prefix="ac_")
    p = os.path.join(d, "r.agentcraft.json"); json.dump(report, open(p, "w"))
    o = subprocess.run([sys.executable, "-I", os.path.join(ac, "render", "agentcraft_card.py"), "--report", p, "--summary-only"],
                       capture_output=True, text=True)
    return o.returncode, (o.stderr.strip() or o.stdout.strip()).splitlines()[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-report", action="store_true")
    ap.add_argument("--agentcraft")
    args = ap.parse_args()
    C = json.load(open(os.path.join(ROOT, "data", "counters.json")))
    res, overall, ver, app = compute(C)
    print(f"{'sub-signal':28s} {'e':>2} {'a':>2} {'d':>2} {'m':>2} {'v':>2}  score")
    for pk, p in res.items():
        print(f"{pk} {NAMES[pk]}: {p['score_exact']}")
        for k, v in p["sub_signals"].items():
            sc = v["score"] if v["measured"] else f"unmeasured ({v['limitations']})"
            print(f"  {k:26s} {v['eligible']:>2} {v['applied']:>2} {v['declined']:>2} {v['missed']:>2} {v['verified_outcome']:>2}  {sc}")
    print(f"\nOVERALL {overall} -> {half_up(overall)} ({'diamond' if overall >= 85 else 'below diamond'})")
    print(f"VERIFIED {ver}/{app} = {100 * ver / app:.1f}%")
    # invariants (SPEC 2d 7-10) on the sum roll-up, and the episode ceiling (11)
    E = C["window"]["task_episodes"]; problems = []
    for pk, p in res.items():
        for k, v in p["sub_signals"].items():
            if v["eligible"] != v["applied"] + v["declined"] + v["missed"]: problems.append((k, "partition"))
            if v["verified_outcome"] > v["applied"]: problems.append((k, "verified>applied"))
            if v["eligible"] > E: problems.append((k, "sub-signal eligible > episodes"))
    print("per-sub-signal checks (partition, verified<=applied, eligible<=episodes):", "OK" if not problems else problems)
    print(f"invariant 11 (pillar eligible <= {E} episodes):")
    for pk in res:
        print(f"  {pk}: sum roll-up {res[pk]['partition_sum']['eligible']}, smallest containing roll-up {min_containing_rollup(res, pk)}"
              f" -> {'satisfiable' if min_containing_rollup(res, pk) <= E else 'UNSATISFIABLE'}")
    S = scenarios(C)
    print("\nsensitivity (overall):"); [print(f"  {k}: {v}") for k, v in S.items()]
    got = {"overall": overall, "verified": ver, "applied": app, "pillars": {pk: p["score"] for pk, p in res.items()}}
    ok = got == EXPECTED
    print("\npublished numbers reproduced:", "YES" if ok else f"NO -> {got}")
    json.dump({"pillars": {pk: {"score": p["score"], "score_exact": p["score_exact"]} for pk, p in res.items()},
               "overall": overall, "verified": ver, "applied": app, "sensitivity": S},
              open(os.path.join(ROOT, "data", "results.json"), "w"), indent=1)
    if args.write_report or args.agentcraft:
        rep = public_report(C, res, overall, ver, app, S)
        json.dump(rep, open(os.path.join(ROOT, "data", "agentcraft-report.public.json"), "w"), indent=1, ensure_ascii=False)
        print("wrote data/agentcraft-report.public.json")
        if args.agentcraft:
            code, msg = validate(args.agentcraft, rep)
            print(f"official validator: exit {code}: {msg}")
            diag = copy.deepcopy(rep); diag["coverage"].pop("task_episodes"); diag["coverage"].pop("episodes")
            code2, msg2 = validate(args.agentcraft, diag)
            print(f"diagnostic (episode count removed, ceiling skipped): exit {code2}: {msg2}")
    return 0 if ok and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
