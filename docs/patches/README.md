# Patches for sibling repositories

Commits prepared in a cloud session that had read-only access to the target repository. Apply
from the target repository's root with `git am <path to patch>`; each applies cleanly on the
commit named below.

| Patch | Target | Base commit | What |
|---|---|---|---|
| `adaptive_safety_bootstrap_ci.patch` | RohanChavan0701/adaptive-safety | `cb9e25c` (main, 2026-11-30; rebased from `db4171b` after the README rewrite) | Real bootstrap intervals from the saved confusion counts (`scripts/bootstrap_ci_from_counts.py`, results, 6 tests, CI step); README gains an "Uncertainty" subsection under the JBB table and the write-up changes "beats" to "matches" on recall. Applied and pushed as `4e1854b` |

The QualityBench load-sweep commit that used to live here as `rsi_pilot/cloud/qb_load_sweep.patch` is
on that repository's `main` since 2026-11-29 and the patch is kept only because the Modal launcher
applies it inside its image.
