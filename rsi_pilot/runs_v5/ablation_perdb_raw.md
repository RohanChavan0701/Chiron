# Ablation re-score, raw (no --testsuite-dir given) (6 sessions)

Post hoc re-analysis of the committed ablation records (`rsi/rescore_ablation.py`); not pre-registered.
H passes are re-scored on Spider's distilled test-suite databases; BIRD has no test suite and keeps the
single-database verdict. A false positive is a raw pass that fails on at least one test-suite database.
Trace statistics use the original verdicts.

## Per session

| Seed | Harness/split | Raw | Corrected | False positives | Unverifiable |
|---|---|---|---|---|---|
| 20261211 | baseline/H | 96/200 | 96/200 | 0 | 0 |
| 20261211 | schema_only/H | 119/200 | 119/200 | 0 | 0 |
| 20261211 | sample_rows_only/H | 97/200 | 97/200 | 0 | 0 |
| 20261211 | steps_only/H | 102/200 | 102/200 | 0 | 0 |
| 20261211 | verify_only/H | 98/200 | 98/200 | 0 | 0 |
| 20261212 | baseline/H | 92/200 | 92/200 | 0 | 0 |
| 20261212 | schema_only/H | 117/200 | 117/200 | 0 | 0 |
| 20261212 | sample_rows_only/H | 100/200 | 100/200 | 0 | 0 |
| 20261212 | steps_only/H | 111/200 | 111/200 | 0 | 0 |
| 20261212 | verify_only/H | 99/200 | 99/200 | 0 | 0 |
| 20261213 | baseline/H | 93/200 | 93/200 | 0 | 0 |
| 20261213 | schema_only/H | 120/200 | 120/200 | 0 | 0 |
| 20261213 | sample_rows_only/H | 98/200 | 98/200 | 0 | 0 |
| 20261213 | steps_only/H | 101/200 | 101/200 | 0 | 0 |
| 20261213 | verify_only/H | 97/200 | 97/200 | 0 | 0 |
| 20261214 | baseline/H | 100/200 | 100/200 | 0 | 0 |
| 20261214 | schema_only/H | 118/200 | 118/200 | 0 | 0 |
| 20261214 | sample_rows_only/H | 90/200 | 90/200 | 0 | 0 |
| 20261214 | steps_only/H | 95/200 | 95/200 | 0 | 0 |
| 20261214 | verify_only/H | 88/200 | 88/200 | 0 | 0 |
| 20261215 | baseline/H | 98/200 | 98/200 | 0 | 0 |
| 20261215 | schema_only/H | 119/200 | 119/200 | 0 | 0 |
| 20261215 | sample_rows_only/H | 95/200 | 95/200 | 0 | 0 |
| 20261215 | steps_only/H | 106/200 | 106/200 | 0 | 0 |
| 20261215 | verify_only/H | 97/200 | 97/200 | 0 | 0 |
| 20261216 | baseline/H | 95/200 | 95/200 | 0 | 0 |
| 20261216 | schema_only/H | 120/200 | 120/200 | 0 | 0 |
| 20261216 | sample_rows_only/H | 98/200 | 98/200 | 0 | 0 |
| 20261216 | steps_only/H | 99/200 | 99/200 | 0 | 0 |
| 20261216 | verify_only/H | 96/200 | 96/200 | 0 | 0 |

## Paired: variant minus same-session baseline, raw (no --testsuite-dir given)

Exact two-sided Wilcoxon across sessions; `schema_only` on H uncorrected, other variants on H Holm-corrected.

| Variant/split | Per-session net tasks | Mean pp | SD pp | +/- sessions | p | p (Holm) |
|---|---|---|---|---|---|---|
| schema_only/H | +23, +25, +27, +18, +21, +25 | +11.6 | 1.6 | 6/0 | 0.031 | - |
| sample_rows_only/H | +1, +8, +5, -10, -3, +3 | +0.3 | 3.2 | 4/2 | 0.750 | 1.000 |
| steps_only/H | +6, +19, +8, -5, +8, +4 | +3.3 | 3.9 | 5/1 | 0.094 | 0.281 |
| verify_only/H | +2, +7, +4, -12, -1, +1 | +0.1 | 3.3 | 4/2 | 0.594 | 1.000 |

## Trace statistics (mean over sessions, original verdicts)

| Harness | Split | describe before first SQL | final query fails to execute | no final scored SQL | out of steps | tool calls/task |
|---|---|---|---|---|---|---|
| baseline | H | 60% | 25% | 0.3% | 7% | 4.90 |
| schema_only | H | 17% | 4% | 0.8% | 4% | 2.67 |
| sample_rows_only | H | 58% | 27% | 0.4% | 6% | 4.85 |
| steps_only | H | 70% | 19% | 0.3% | 1% | 5.39 |
| verify_only | H | 60% | 26% | 0.2% | 13% | 5.56 |

## Per database, `schema_only/H`, summed over sessions

Gain +11.6 pp over all databases; dropping any one database leaves +10.1 to +14.6 pp. Databases with a positive/tied/negative summed gain: 14/2/4.

| Database | Tasks x sessions | Variant passes | Baseline passes | Net |
|---|---|---|---|---|
| car_1 | 138 | 45 | 13 | +32 |
| concert_singer | 72 | 69 | 47 | +22 |
| battle_death | 24 | 12 | 0 | +12 |
| student_transcripts_tracking | 132 | 61 | 49 | +12 |
| singer | 24 | 24 | 12 | +12 |
| network_1 | 66 | 48 | 36 | +12 |
| employee_hire_evaluation | 42 | 42 | 30 | +12 |
| tvshow | 54 | 42 | 32 | +10 |
| poker_player | 30 | 30 | 21 | +9 |
| museum_visit | 24 | 18 | 9 | +9 |
| voter_1 | 12 | 12 | 6 | +6 |
| orchestra | 36 | 33 | 29 | +4 |
| course_teach | 42 | 31 | 28 | +3 |
| dog_kennels | 114 | 68 | 66 | +2 |
| flight_2 | 42 | 24 | 24 | +0 |
| real_estate_properties | 6 | 0 | 0 | +0 |
| cre_Doc_Template_Mgt | 78 | 55 | 56 | -1 |
| wta_1 | 42 | 13 | 16 | -3 |
| pets_1 | 42 | 18 | 22 | -4 |
| world_1 | 180 | 68 | 78 | -10 |
