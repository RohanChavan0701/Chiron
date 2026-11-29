"""Re-score the saved single-field ablation on Spider's distilled test suites, on Modal, CPU only.

One `modal run --detach cloud/modal_rescore.py` from the laptop does everything server side:
  prepare (CPU): download the test-suite databases (1.27 GB zip, the Google Drive link in the
      README of github.com/taoyds/test-suite-sql-eval) into the `chiron-data` volume next to the
      Spider and BIRD data the ablation already uploaded there, unzip once, record the SHA-256.
  rescore (CPU): run `python -m rsi.rescore_ablation` against the committed ablation records
      (built into the image from the working tree) with that test-suite folder, Spider dev.json
      and BIRD from the volume; write the report and JSON to the `chiron-ablation-out` volume
      under rescore/<run id>/ and return the markdown, which the local entrypoint saves to
      runs_v5/ablation_testsuite.md for committing.

This is a post hoc re-analysis of committed records (not pre-registered), so the result may be
printed. No GPU. Cost guard: everything at its timeout is under BUDGET_USD.

Offline helper: python cloud/modal_rescore.py plan
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import modal

APP_NAME = "chiron-rescore"
TESTSUITE_DRIVE_ID = "1mkCx2GOFIqNesD4y8TDAO1yX1QZORP5w"   # test-suite-sql-eval README, read 2026-11-29
TESTSUITE_ZIP = "spider_testsuite_databases.zip"
PROBE_DB = "concert_singer"                               # a Spider dev database every test suite holds

PRICE_SOURCE = "https://modal.com/pricing (read 2026-11-27)"
CPU_CORE_PRICE_PER_S = 0.0000131
MEM_GIB_PRICE_PER_S = 0.00000222
BUDGET_USD = 2.0
PREP_CPU, PREP_MEM_MIB, PREP_MINUTES = 2.0, 4096, 60
RESCORE_CPU, RESCORE_MEM_MIB, RESCORE_MINUTES = 4.0, 8192, 180
SEEDS = (20261211, 20261212, 20261213, 20261214, 20261215, 20261216)
FROZEN = "frozen_v5_s20261211.yaml"                       # any seed: H and B are the same tasks

LOCAL_REPO = Path(__file__).resolve().parents[1]
IMAGE_REPO = "/opt/chiron/rsi_pilot"
IMAGE_HARNESS = "/opt/chiron/harness"
DATA_MOUNT = "/vol/data"
OUT_MOUNT = "/vol/out"
DATA_IN_VOLUME = f"{DATA_MOUNT}/Chiron/rsi_pilot/data"
TESTSUITE_IN_VOLUME = f"{DATA_IN_VOLUME}/testsuite"
WORK = "/tmp/chiron_rescore"
IGNORE = ["data", ".venv", "**/cache", "**/__pycache__", "**/.pytest_cache", "runs_v6", "runs_v7", "figures",
          "runs_v5/ablation_modal_run", "runs_v5/*/logs", "runs_v5/*/arm_*"]
USED_PATTERNS = ["rsi/*", "cloud/modal_rescore.py", "third_party/*", "runs_v5/s*/ablation/*", "frozen_v5*.yaml"]


class CostGuardError(RuntimeError):
    pass


class DirtyTreeError(RuntimeError):
    pass


# ---------------- pure helpers (tested offline) ----------------

def worst_case_usd() -> float:
    prep = PREP_MINUTES * 60 * (PREP_CPU * CPU_CORE_PRICE_PER_S + PREP_MEM_MIB / 1024 * MEM_GIB_PRICE_PER_S)
    res = RESCORE_MINUTES * 60 * (RESCORE_CPU * CPU_CORE_PRICE_PER_S + RESCORE_MEM_MIB / 1024 * MEM_GIB_PRICE_PER_S)
    return prep + res


def check_budget(budget: float = BUDGET_USD) -> float:
    w = worst_case_usd()
    if w > budget + 1e-9:
        raise CostGuardError(f"worst case {w:.2f} USD exceeds the budget {budget:.2f} USD")
    return w


def find_testsuite_dir(root: Path, probe: str = PROBE_DB) -> Path | None:
    """The folder that holds one sub-folder per database (each with .sqlite files), wherever the
    zip put it: root/database/, root/<name>/database/, or root itself. Skips macOS zip debris
    (`__MACOSX/` folders of 212-byte `._*.sqlite` resource forks), which sorts first and
    otherwise wins: the first run on 2026-11-29 picked it and every pass came out unverifiable."""
    for cand in sorted(Path(root).rglob(probe)):
        if "__MACOSX" in cand.parts or not cand.is_dir():
            continue
        if any(not p.name.startswith("._") for p in cand.glob("*.sqlite")):
            return cand.parent
    return None


def run_id(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")


def _porcelain_paths(line: str) -> list[str]:
    body = line[3:] if len(line) > 3 else ""
    parts = body.split(" -> ") if " -> " in body else [body]
    return [p.strip().strip('"') for p in parts if p.strip()]


def dirty_used_files(porcelain: str, prefix: str = "rsi_pilot/", patterns=USED_PATTERNS) -> list[str]:
    import fnmatch
    bad = []
    for line in porcelain.splitlines():
        if not line.strip():
            continue
        for p in _porcelain_paths(line):
            if p.startswith(prefix):
                rel = p[len(prefix):]
                if any(fnmatch.fnmatchcase(rel, pat) for pat in patterns):
                    bad.append(line.rstrip())
                    break
    return bad


def git_state(repo: Path = LOCAL_REPO) -> tuple[str, list[str]]:
    def g(*a):
        return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True).stdout
    commit = g("rev-parse", "HEAD").strip()
    prefix = g("rev-parse", "--show-prefix").strip()
    if prefix and not prefix.endswith("/"):
        prefix += "/"
    return commit, dirty_used_files(g("status", "--porcelain=v1", "--untracked-files=all"), prefix)


def require_clean_tree(repo: Path = LOCAL_REPO) -> str:
    commit, bad = git_state(repo)
    if bad:
        raise DirtyTreeError("uncommitted changes in files the run uses (commit them first):\n  " + "\n  ".join(bad))
    return commit


# ---------------- Modal definitions ----------------

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("bash", "curl", "ca-certificates", "sqlite3", "unzip")
    .pip_install_from_requirements(str(LOCAL_REPO / "requirements.txt"))
    .pip_install("gdown>=5.2")
    .env({"PYTHONUNBUFFERED": "1"})
    .add_local_dir(str(LOCAL_REPO), remote_path=IMAGE_REPO, ignore=IGNORE)
    .add_local_file(str(LOCAL_REPO.parent / "harness" / "__init__.py"), f"{IMAGE_HARNESS}/__init__.py")
    .add_local_file(str(LOCAL_REPO.parent / "harness" / "evaluator.py"), f"{IMAGE_HARNESS}/evaluator.py")
)

data_vol = modal.Volume.from_name("chiron-data", create_if_missing=True, version=2)
out_vol = modal.Volume.from_name("chiron-ablation-out", create_if_missing=True, version=2)
app = modal.App(APP_NAME, image=image)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@app.function(cpu=(PREP_CPU, PREP_CPU), memory=(PREP_MEM_MIB, PREP_MEM_MIB), timeout=PREP_MINUTES * 60,
              volumes={DATA_MOUNT: data_vol})
def prepare() -> dict:
    """Idempotent: downloads and unzips the test suites into the data volume once."""
    ts_root = Path(TESTSUITE_IN_VOLUME)
    marker = ts_root / "DOWNLOADED.json"
    if marker.is_file() and find_testsuite_dir(ts_root):
        return json.loads(marker.read_text())
    if not Path(DATA_IN_VOLUME, "spider", "dev.json").is_file():
        raise RuntimeError(f"{DATA_IN_VOLUME}/spider/dev.json missing: the ablation's data upload is not in chiron-data")
    ts_root.mkdir(parents=True, exist_ok=True)
    zip_path = Path(WORK) / TESTSUITE_ZIP
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    # id is positional: gdown 6.x removed --id (verified 2026-11-29 with gdown 6.5.2)
    r = subprocess.run(["gdown", TESTSUITE_DRIVE_ID, "-O", str(zip_path)], capture_output=True, text=True)
    if r.returncode != 0 or not zip_path.is_file():
        raise RuntimeError(f"gdown failed: {(r.stdout + r.stderr)[-1500:]}")
    h = hashlib.sha256()
    with open(zip_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    if not zipfile.is_zipfile(zip_path):
        head = zip_path.read_bytes()[:200]
        raise RuntimeError(f"download is not a zip ({zip_path.stat().st_size} bytes); starts with {head!r}")
    tmp = ts_root / "_extract_tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        if any(n.startswith("/") or ".." in Path(n).parts for n in names):
            raise RuntimeError("zip has unsafe member paths")
        z.extractall(tmp)
    found = find_testsuite_dir(tmp)
    if found is None:
        raise RuntimeError(f"no {PROBE_DB}/*.sqlite in the archive; top-level entries: {sorted({n.split('/')[0] for n in names})[:10]}")
    final = ts_root / "database"
    if final.exists():
        shutil.rmtree(final)
    found.rename(final)
    shutil.rmtree(tmp, ignore_errors=True)
    dbs = sorted(p.name for p in final.iterdir() if p.is_dir())
    rec = {"time": _now(), "drive_id": TESTSUITE_DRIVE_ID, "zip_sha256": h.hexdigest(),
           "zip_bytes": zip_path.stat().st_size, "databases": len(dbs),
           "sqlite_files": sum(1 for _ in final.rglob("*.sqlite"))}
    marker.write_text(json.dumps(rec, indent=1))
    data_vol.commit()
    zip_path.unlink(missing_ok=True)
    return rec


@app.function(cpu=(RESCORE_CPU, RESCORE_CPU), memory=(RESCORE_MEM_MIB, RESCORE_MEM_MIB),
              timeout=RESCORE_MINUTES * 60, volumes={DATA_MOUNT: data_vol.with_mount_options(read_only=True),
                                                      OUT_MOUNT: out_vol})
def rescore(git_commit: str) -> dict:
    rid = run_id()
    out_dir = Path(OUT_MOUNT) / "rescore" / rid
    out_dir.mkdir(parents=True, exist_ok=True)
    work = Path(WORK) / "rsi_pilot"
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(IMAGE_REPO, work, symlinks=True)
    shutil.copytree(IMAGE_HARNESS, work.parent / "harness", dirs_exist_ok=True)
    (work / "data").mkdir(exist_ok=True)
    for sub in ("spider", "bird_minidev"):
        os.symlink(f"{DATA_IN_VOLUME}/{sub}", work / "data" / sub)
    ts = find_testsuite_dir(Path(TESTSUITE_IN_VOLUME))
    if ts is None:
        raise RuntimeError("test-suite databases not in the volume; prepare did not run")
    env = dict(os.environ, RSI_HARNESS_KIND="agent", RSI_FROZEN=FROZEN, PYTHONPATH=str(work))
    runs = [f"runs_v5/s{s}" for s in SEEDS if (work / f"runs_v5/s{s}/ablation/ablation.json").is_file()]
    cmd = [sys.executable, "-m", "rsi.rescore_ablation", "--runs", *runs, "--testsuite-dir", str(ts),
           "--out", str(out_dir / "ablation_testsuite.md"), "--json", str(out_dir / "ablation_testsuite.json")]
    r = subprocess.run(cmd, cwd=str(work), env=env, capture_output=True, text=True)
    (out_dir / "rescore_stdout.log").write_text(r.stdout)
    (out_dir / "rescore_stderr.log").write_text(r.stderr)
    (out_dir / "run_record.json").write_text(json.dumps({
        "time": _now(), "chiron_commit": git_commit, "sessions": runs, "testsuite_dir": str(ts),
        "testsuite_record": json.loads((Path(TESTSUITE_IN_VOLUME) / "DOWNLOADED.json").read_text()),
        "exit_code": r.returncode}, indent=1))
    out_vol.commit()
    if r.returncode != 0:
        raise RuntimeError(f"rescore_ablation exit {r.returncode}: {r.stderr[-2000:]}")
    return {"run_id": rid, "markdown": (out_dir / "ablation_testsuite.md").read_text(),
            "stderr": r.stderr[-2000:], "sessions": len(runs)}


@app.local_entrypoint()
def main():
    commit = require_clean_tree()
    print(f"cost guard: worst case {check_budget():.2f} USD (CPU only), prices from {PRICE_SOURCE}; commit {commit}")
    rec = prepare.remote()
    print(f"test suites in volume: {rec['databases']} databases, {rec['sqlite_files']} sqlite files, zip sha256 {rec['zip_sha256'][:16]}")
    res = rescore.remote(commit)
    local = LOCAL_REPO / "runs_v5" / "ablation_testsuite.md"
    local.write_text(res["markdown"])
    print(res["markdown"])
    if res["stderr"].strip():
        print("notes:", res["stderr"].strip())
    print(f"\nwrote {local} (also in volume chiron-ablation-out under rescore/{res['run_id']}/); commit it.")


def _cli(argv: list[str]) -> int:
    print(f"cost guard: worst case {check_budget():.2f} USD (CPU only)")
    commit, bad = git_state()
    print(f"git commit {commit}")
    print("tree: clean for the run" if not bad else "tree: DIRTY, launch would be refused:\n  " + "\n  ".join(bad))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
