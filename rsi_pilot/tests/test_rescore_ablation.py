"""Offline tests for rsi/rescore_ablation.py on synthetic records; no data, no test suite."""
from rsi.rescore_ablation import (analyse, corrected_vector, describe_before_sql, leave_one_db_out,
                                  per_db_gains, report, trace_stats)


def rec(tid, ok, tools=("describe", "run_sql", "submit"), err="", sql="SELECT 1", ended="submitted"):
    return {"task_id": tid, "pass": ok, "pred_sql": sql, "pred_error": err, "ended": ended,
            "attempts": [{"tool": t, "arg": ""} for t in tools], "n_attempts": len(tools)}


def test_describe_before_sql():
    assert describe_before_sql(rec("a", True, ("list_tables", "describe", "run_sql")))
    assert not describe_before_sql(rec("a", True, ("run_sql", "describe", "submit")))
    assert not describe_before_sql(rec("a", True, ("submit",)))
    assert not describe_before_sql({"task_id": "a", "pass": False, "attempts": []})


def test_trace_stats():
    recs = [rec("a", True), rec("b", False, ("run_sql", "submit"), err="no such column"),
            rec("c", False, ("run_sql",), sql="", ended="out_of_steps")]
    s = trace_stats(recs)
    assert s["n"] == 3 and abs(s["describe_first"] - 1 / 3) < 1e-9
    assert abs(s["final_exec_error"] - 1 / 3) < 1e-9 and abs(s["no_sql"] - 1 / 3) < 1e-9
    assert abs(s["out_of_steps"] - 1 / 3) < 1e-9


def test_corrected_vector_flips_only_raw_passes_and_counts():
    recs = [rec("a", True, sql="A"), rec("b", True, sql="B"), rec("c", False, sql="C"), rec("d", True, sql="D")]
    gold = {k: "G" for k in "abcd"}; db = {k: "db1" for k in "abcd"}
    verdict = lambda d, g, p: {"A": True, "B": False, "C": True, "D": None}[p]
    cache = {}
    vec, fp, unv = corrected_vector(recs, gold, db, verdict, cache)
    assert vec == {"a": True, "b": False, "c": False, "d": True} and fp == 1 and unv == 1
    assert ("c", "C") not in cache          # a raw failure is never re-scored
    raw, fp0, unv0 = corrected_vector(recs, gold, db, None)
    assert raw == {"a": True, "b": True, "c": False, "d": True} and fp0 == 0 and unv0 == 0


def test_per_db_and_leave_one_out():
    db = {"a": "x", "b": "x", "c": "y", "d": "z"}
    base = {"a": False, "b": False, "c": True, "d": False}
    var = {"a": True, "b": True, "c": False, "d": False}
    g = per_db_gains(base, var, db)
    assert g == {"x": (2, 0, 2), "y": (0, 1, 1), "z": (0, 0, 1)}
    full, lo, hi = leave_one_db_out(g)
    assert abs(full - 25.0) < 1e-9            # (2 - 1) / 4 tasks
    # drop x: y,z -> (0 - 1)/2 = -50 pp; drop y: x,z -> 2/3 = +66.7; drop z: x,y -> 1/3 = +33.3
    assert abs(lo - -50.0) < 1e-9 and abs(hi - 200 / 3) < 1e-9


def test_analyse_and_report_paired_over_sessions():
    db = {f"t{i}": ("x" if i < 3 else "y") for i in range(6)}
    gold = {k: "G" for k in db}
    def session(seed, var_extra):
        base = [rec(f"t{i}", i < 2, sql=f"b{i}") for i in range(6)]
        var = [rec(f"t{i}", i < 2 + var_extra, ("run_sql", "submit"), sql=f"v{i}") for i in range(6)]
        return {"seed": seed, "results": {"baseline": {"H": base}, "schema_only": {"H": var}}}
    sessions = [session(1, 2), session(2, 3), session(3, 2)]
    # test suite rejects one variant pass per session (task t2), accepts the rest
    verdict = lambda d, g, p: p != "v2"
    a = analyse(sessions, gold, db, verdict, splits=("H",))
    p = a["paired"]["schema_only/H"]
    assert p["net"] == [1, 2, 1] and p["positive"] == 3 and p["negative"] == 0
    assert a["per_session"][0]["schema_only/H"]["false_positives"] == 1
    assert a["per_session"][0]["baseline/H"]["false_positives"] == 0
    assert a["traces"]["baseline"]["H"][0]["describe_first"] == 1.0
    assert a["traces"]["schema_only"]["H"][0]["describe_first"] == 0.0
    md = report(a)
    assert "test-suite-corrected" in md and "| schema_only/H |" in md and "Per database" in md
    assert "not pre-registered" in md


def test_holm_shown_only_on_non_primary_H_rows():
    db = {f"t{i}": "x" for i in range(4)}
    gold = {k: "G" for k in db}
    def session(seed):
        base = [rec(f"t{i}", i < 1, sql=f"b{i}") for i in range(4)]
        so = [rec(f"t{i}", i < 2, sql=f"s{i}") for i in range(4)]
        st = [rec(f"t{i}", i < 3, sql=f"k{i}") for i in range(4)]
        return {"seed": seed, "results": {"baseline": {"H": base, "B": base}, "schema_only": {"H": so, "B": so},
                                          "steps_only": {"H": st, "B": st}}}
    a = analyse([session(1), session(2)], gold, db, None)
    md = report(a)
    rows = {ln.split("|")[1].strip(): ln for ln in md.splitlines() if ln.startswith("| ") and "/" in ln.split("|")[1]}
    assert rows["schema_only/H"].rstrip("|").rstrip().endswith("-")        # primary: uncorrected
    assert rows["steps_only/B"].rstrip("|").rstrip().endswith("-")         # BIRD rows never Holm
    assert not rows["steps_only/H"].rstrip("|").rstrip().endswith("-")     # extra variant on H: Holm shown


def test_vendored_gold_file_maps_every_held_out_task_to_one_of_twenty_databases():
    import glob, json
    from pathlib import Path
    from rsi.config import ROOT
    from rsi.rescore_ablation import GOLD_FILE, tasks_from_gold_file
    tasks = tasks_from_gold_file(GOLD_FILE)
    assert len(tasks) == 1034 and tasks["spider_dev_0"].db_id == "concert_singer"
    sessions = sorted(glob.glob(str(ROOT / "runs_v5" / "s2026121?" / "ablation" / "baseline_H.json")))
    if not sessions:
        return
    ids = {r["task_id"] for r in json.loads(Path(sessions[0]).read_text())["records"]}
    assert len(ids) == 200 and ids <= set(tasks)
    assert len({tasks[t].db_id for t in ids}) == 20
