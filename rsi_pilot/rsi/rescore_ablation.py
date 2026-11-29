"""Re-score the saved single-field ablation on Spider's distilled test suites, CPU only.

The ablation (rsi/ablate.py, PREDICTION_schema_only.md) reports raw execution accuracy: a
prediction passes if it returns the gold query's rows on the one evaluation database. Run 5's
audit found 19% to 25% of such passes fail on Spider's distilled test-suite databases (Zhong et
al. 2020), which hold several databases per schema built to separate near-miss queries. The
saved records carry every predicted query, so the stricter comparison needs no new inference:
this module re-runs rsi.audit.testsuite_pass on each pass and reports the corrected numbers,
paired per session as the ablation does, plus two post hoc breakdowns the raw report lacks:
per-database gains and leave-one-database-out means (is the gain one database?), and trace
statistics (did the agent describe tables before writing SQL; did its final query execute; was
there any final scored SQL at all: the harness scores the last attempted query when nothing is
submitted, so an empty `pred_sql` means neither a submit nor a run_sql happened).

Everything here is a re-analysis of committed records. It was not pre-registered; say so
wherever its numbers appear. The trace statistics use the original single-database verdicts.

Needs: the Spider test-suite `database/` folder (1.27 GB, the Google Drive link in the README of
github.com/taoyds/test-suite-sql-eval, not committed). Spider dev metadata (gold SQL, database id)
comes from data/spider/dev.json when present, else from the vendored
third_party/spider_dev_gold/gold_example.txt. BIRD Mini-Dev under data/bird_minidev is optional
(the BIRD rows are skipped with a note if absent). Spider train and the split files are not needed.
  RSI_HARNESS_KIND=agent RSI_FROZEN=frozen_v5_s20261211.yaml python -m rsi.rescore_ablation \
      --runs runs_v5/s2026121? --testsuite-dir data/testsuite/database --out runs_v5/ablation_testsuite.md
Without --testsuite-dir only the trace statistics and raw per-database breakdowns are written.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import fmean, stdev
from typing import Callable

from rsi.config import ROOT
from rsi.pool import holm, wilcoxon_exact

Verdict = Callable[[str, str, str], bool | None]   # (db_id, gold_sql, pred_sql) -> test-suite pass, or None


# ---------------- pure helpers (tested offline) ----------------

def describe_before_sql(rec: dict) -> bool:
    """True if the agent called describe before its first run_sql or submit."""
    for a in rec.get("attempts", []):
        if a.get("tool") == "describe":
            return True
        if a.get("tool") in ("run_sql", "submit"):
            return False
    return False


def trace_stats(records: list[dict]) -> dict:
    n = len(records)
    if not n:
        return {"n": 0}
    return {
        "n": n,
        "describe_first": sum(describe_before_sql(r) for r in records) / n,
        "final_exec_error": sum(1 for r in records if r.get("pred_error")) / n,
        "no_sql": sum(1 for r in records if not r.get("pred_sql")) / n,
        "out_of_steps": sum(1 for r in records if r.get("ended") == "out_of_steps") / n,
        "mean_attempts": fmean(r.get("n_attempts", len(r.get("attempts", []))) for r in records),
    }


def corrected_vector(records: list[dict], gold: dict[str, str], db_of: dict[str, str], verdict: Verdict | None,
                     cache: dict | None = None) -> tuple[dict[str, bool], int, int]:
    """Per-task pass after test-suite re-scoring: a raw pass stays a pass only if the test
    suite agrees (None = unverifiable, kept as the raw verdict and counted). Returns
    (vector, false_positives, unverifiable). With verdict None the raw vector is returned."""
    vec, fp, unv = {}, 0, 0
    for r in records:
        tid, raw = r["task_id"], bool(r["pass"])
        if not raw or verdict is None:
            vec[tid] = raw
            continue
        key = (tid, r.get("pred_sql", ""))
        if cache is not None and key in cache:
            v = cache[key]
        else:
            v = verdict(db_of[tid], gold[tid], r.get("pred_sql", ""))
            if cache is not None:
                cache[key] = v
        if v is None:
            unv += 1
            vec[tid] = True
        elif v is False:
            fp += 1
            vec[tid] = False
        else:
            vec[tid] = True
    return vec, fp, unv


def per_db_gains(base: dict[str, bool], var: dict[str, bool], db_of: dict[str, str]) -> dict[str, tuple[int, int, int]]:
    """db -> (variant passes, baseline passes, tasks) over the tasks both vectors hold."""
    out: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for tid in base.keys() & var.keys():
        d = out[db_of[tid]]
        d[0] += int(var[tid]); d[1] += int(base[tid]); d[2] += 1
    return {db: tuple(v) for db, v in out.items()}


def leave_one_db_out(gains_by_db: dict[str, tuple[int, int, int]]) -> tuple[float, float, float]:
    """(full gain pp, min, max) of the gain in percentage points when each database is dropped."""
    def pp(items):
        v = sum(x[0] for x in items); b = sum(x[1] for x in items); n = sum(x[2] for x in items)
        return 100 * (v - b) / n if n else 0.0
    full = pp(gains_by_db.values())
    lodo = [pp([g for d, g in gains_by_db.items() if d != drop]) for drop in gains_by_db]
    return full, (min(lodo) if lodo else full), (max(lodo) if lodo else full)


def _sd(xs):
    return stdev(xs) if len(xs) > 1 else 0.0


def analyse(sessions: list[dict], gold: dict[str, str], db_of: dict[str, str], verdict: Verdict | None,
            splits=("H", "B"), primary: str = "schema_only") -> dict:
    """sessions: [{seed, results: {name: {split: records}}}]. Returns everything the report prints."""
    cache: dict = {}
    out = {"n_sessions": len(sessions), "rescored": verdict is not None, "splits": list(splits),
           "per_session": [], "paired": {}, "traces": {}, "per_db": {}, "lodo": {}}
    names = sorted({n for s in sessions for n in s["results"]}, key=lambda n: (n != "baseline", n != primary, n))
    vectors: dict[tuple, dict[str, bool]] = {}
    for s in sessions:
        row = {"seed": s["seed"]}
        for name in names:
            for split in splits:
                recs = s["results"].get(name, {}).get(split)
                if recs is None:
                    continue
                v = verdict if split == "H" else None          # BIRD has no test suite
                vec, fp, unv = corrected_vector(recs, gold, db_of, v, cache)
                vectors[(s["seed"], name, split)] = vec
                raw = sum(bool(r["pass"]) for r in recs)
                row[f"{name}/{split}"] = {"raw": raw, "corrected": sum(vec.values()), "n": len(recs),
                                          "false_positives": fp, "unverifiable": unv}
                out["traces"].setdefault(name, {}).setdefault(split, []).append(trace_stats(recs))
        out["per_session"].append(row)
    for name in names:
        if name == "baseline":
            continue
        for split in splits:
            pairs = [(vectors[(s["seed"], "baseline", split)], vectors[(s["seed"], name, split)]) for s in sessions
                     if (s["seed"], name, split) in vectors and (s["seed"], "baseline", split) in vectors]
            if not pairs:
                continue
            net = [sum(v.values()) - sum(b.values()) for b, v in pairs]
            n = [len(b) for b, _ in pairs]
            pp = [100 * d / k for d, k in zip(net, n)]
            out["paired"][f"{name}/{split}"] = {"net": net, "pp_mean": fmean(pp), "pp_sd": _sd(pp),
                                                "positive": sum(x > 0 for x in net), "negative": sum(x < 0 for x in net),
                                                "p": wilcoxon_exact(net)}
            agg: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
            for b, v in pairs:
                for db, g in per_db_gains(b, v, db_of).items():
                    for i in range(3):
                        agg[db][i] += g[i]
            gains = {db: tuple(g) for db, g in agg.items()}
            out["per_db"][f"{name}/{split}"] = gains
            out["lodo"][f"{name}/{split}"] = leave_one_db_out(gains)
    extras = {k: v["p"] for k, v in out["paired"].items() if k.endswith("/H") and not k.startswith(primary + "/")}
    out["holm_H"] = holm(extras) if extras else {}
    return out


def report(a: dict, primary: str = "schema_only") -> str:
    kind = "test-suite-corrected" if a["rescored"] else "raw (no --testsuite-dir given)"
    lines = [f"# Ablation re-score, {kind} ({a['n_sessions']} sessions)", "",
             "Post hoc re-analysis of the committed ablation records (`rsi/rescore_ablation.py`); not pre-registered.",
             "H passes are re-scored on Spider's distilled test-suite databases; BIRD has no test suite and keeps the",
             "single-database verdict. A false positive is a raw pass that fails on at least one test-suite database.",
             "Trace statistics use the original verdicts.", ""]
    lines += ["## Per session", "", "| Seed | Harness/split | Raw | Corrected | False positives | Unverifiable |",
              "|---|---|---|---|---|---|"]
    for row in a["per_session"]:
        for k, v in row.items():
            if k == "seed":
                continue
            lines.append(f"| {row['seed']} | {k} | {v['raw']}/{v['n']} | {v['corrected']}/{v['n']} | "
                         f"{v['false_positives']} | {v['unverifiable']} |")
    lines += ["", "## Paired: variant minus same-session baseline, " + kind, "",
              f"Exact two-sided Wilcoxon across sessions; `{primary}` on H uncorrected, other variants on H Holm-corrected.", "",
              "| Variant/split | Per-session net tasks | Mean pp | SD pp | +/- sessions | p | p (Holm) |",
              "|---|---|---|---|---|---|---|"]
    for k, v in a["paired"].items():
        name, split = k.split("/")
        ph = a["holm_H"].get(k) if split == "H" and name != primary else None   # holm_H is keyed "name/H"
        lines.append(f"| {k} | {', '.join(f'{x:+d}' for x in v['net'])} | {v['pp_mean']:+.1f} | {v['pp_sd']:.1f} | "
                     f"{v['positive']}/{v['negative']} | {v['p']:.3f} | {f'{ph:.3f}' if ph is not None else '-'} |")
    lines += ["", "## Trace statistics (mean over sessions, original verdicts)", "",
              "| Harness | Split | describe before first SQL | final query fails to execute | no final scored SQL | out of steps | tool calls/task |",
              "|---|---|---|---|---|---|---|"]
    for name, by_split in a["traces"].items():
        for split, rows in by_split.items():
            m = lambda key: fmean(r[key] for r in rows)
            lines.append(f"| {name} | {split} | {m('describe_first'):.0%} | {m('final_exec_error'):.0%} | {m('no_sql'):.1%} | "
                         f"{m('out_of_steps'):.0%} | {m('mean_attempts'):.2f} |")
    for k, gains in a["per_db"].items():
        if not k.startswith(primary):
            continue
        full, lo, hi = a["lodo"][k]
        pos = sum(1 for g in gains.values() if g[0] > g[1]); tie = sum(1 for g in gains.values() if g[0] == g[1])
        neg = len(gains) - pos - tie
        lines += ["", f"## Per database, `{k}`, summed over sessions", "",
                  f"Gain {full:+.1f} pp over all databases; dropping any one database leaves {lo:+.1f} to {hi:+.1f} pp. "
                  f"Databases with a positive/tied/negative summed gain: {pos}/{tie}/{neg}.", "",
                  "| Database | Tasks x sessions | Variant passes | Baseline passes | Net |", "|---|---|---|---|---|"]
        for db, (v, b, n) in sorted(gains.items(), key=lambda kv: kv[1][1] - kv[1][0]):
            lines.append(f"| {db} | {n} | {v} | {b} | {v - b:+d} |")
    return "\n".join(lines)


# ---------------- loading ----------------

def load_sessions(run_dirs: list[Path]) -> list[dict]:
    sessions = []
    for d in run_dirs:
        abl = d / "ablation" / "ablation.json"
        if not abl.exists():
            continue
        summary = json.loads(abl.read_text())
        results: dict[str, dict[str, list[dict]]] = {}
        for name in summary["results"]:
            for split in summary["splits"]:
                f = d / "ablation" / f"{name}_{split}.json"
                if f.exists():
                    results.setdefault(name, {})[split] = json.loads(f.read_text())["records"]
        sessions.append({"seed": summary["seed"], "results": results})
    return sorted(sessions, key=lambda s: s["seed"])


GOLD_FILE = ROOT / "third_party" / "spider_dev_gold" / "gold_example.txt"


def tasks_from_gold_file(path: Path) -> dict:
    """task_id -> Task built from Spider's `gold_example.txt` (one `<sql>\t<db_id>` per dev question,
    dev.json order). Question text is not in that file and is not needed here."""
    from rsi.data import Task
    rows = [l.rsplit("\t", 1) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    bad = [i for i, r in enumerate(rows) if len(r) != 2]
    if bad:
        raise SystemExit(f"{path}: lines {bad[:3]} are not '<sql>\\t<db_id>'")
    return {f"spider_dev_{i}": Task(f"spider_dev_{i}", "spider_dev", db.strip(), "", "", sql.strip())
            for i, (sql, db) in enumerate(rows)}


def load_task_metadata(gold_file: Path | None = None) -> tuple[dict, dict]:
    """task_id -> Task for Spider dev (gold SQL and database id of every H task) and BIRD Mini-Dev
    (optional: skipped with a note if its folder is absent), from the frozen file's data paths.
    Spider dev comes from dev.json when present, else from the vendored gold file (or --gold-file).
    Lighter than rsi.runner.load_context, which also needs Spider train and the split file."""
    from rsi.config import frozen, resolve
    from rsi.data import load_bird, load_spider
    cfg = frozen()
    spider_dir = resolve(cfg["data"]["spider_dir"])
    if gold_file is None and (spider_dir / "dev.json").is_file():
        tasks = {t.task_id: t for t in load_spider(spider_dir, "dev")}
    else:
        gf = Path(gold_file) if gold_file else GOLD_FILE
        if not gf.is_file():
            raise SystemExit(f"neither {spider_dir / 'dev.json'} nor {gf} found")
        tasks = tasks_from_gold_file(gf)
        print(f"note: Spider dev metadata from {gf.name} (no dev.json)", file=sys.stderr)
    bird_dir = resolve(cfg["data"]["bird_dir"])
    if bird_dir.is_dir():
        try:
            tasks.update({t.task_id: t for t in load_bird(bird_dir, cfg["data"].get("bird_json"))})
        except FileNotFoundError as e:
            print(f"note: BIRD skipped ({e})", file=sys.stderr)
    return tasks, cfg


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m rsi.rescore_ablation")
    ap.add_argument("--runs", nargs="+", required=True, help="run-5 seed dirs holding ablation/")
    ap.add_argument("--testsuite-dir", default=None, help="Spider test-suite database/ folder")
    ap.add_argument("--out", default=None, help="markdown report path (default runs_v5/ablation_testsuite.md)")
    ap.add_argument("--json", default=None, help="json dump path")
    ap.add_argument("--gold-file", default=None, help="Spider gold_example.txt to use instead of dev.json "
                    f"(default when dev.json is absent: {GOLD_FILE.relative_to(ROOT)})")
    args = ap.parse_args()
    dirs = [Path(r) if Path(r).is_absolute() else ROOT / r for r in args.runs]
    sessions = load_sessions(dirs)
    if not sessions:
        raise SystemExit("no ablation/ablation.json under the given runs dirs")
    tasks, cfg = load_task_metadata(Path(args.gold_file) if args.gold_file else None)
    gold = {k: t.gold_sql for k, t in tasks.items()}
    db_of = {k: t.db_id for k, t in tasks.items()}
    missing = sorted({r["task_id"] for s in sessions for by in s["results"].values() for recs in by.values()
                      for r in recs} - set(tasks))
    if missing:
        print(f"note: {len(missing)} task ids have no metadata (BIRD data absent?), e.g. {missing[:3]}; "
              "their split is skipped", file=sys.stderr)
        for s in sessions:
            for by in s["results"].values():
                for split in list(by):
                    if any(r["task_id"] not in tasks for r in by[split]):
                        del by[split]
    verdict = None
    if args.testsuite_dir:
        from rsi.audit import testsuite_pass
        ts_dir, ev = Path(args.testsuite_dir), cfg["eval"]
        if not ts_dir.is_dir():
            raise SystemExit(f"{ts_dir} is not a directory")
        verdict = lambda db, g, p: testsuite_pass(ts_dir, db, g, p, ev["keep_distinct"], ev["exec_timeout_s"], ev["verifier"])
    a = analyse(sessions, gold, db_of, verdict)
    if verdict is not None:
        h = [v for row in a["per_session"] for k, v in row.items() if k != "seed" and k.endswith("/H")]
        if sum(v["raw"] for v in h) and sum(v["unverifiable"] for v in h) == sum(v["raw"] for v in h):
            raise SystemExit("every H pass is unverifiable: the test-suite folder holds no usable databases "
                             f"({ts_dir}); no report written")
    md = report(a)
    out = Path(args.out) if args.out else dirs[0].parent / "ablation_testsuite.md"
    out.write_text(md + "\n")
    if args.json:
        Path(args.json).write_text(json.dumps(a, indent=1, default=list))
    print(md)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    sys.exit(main())
