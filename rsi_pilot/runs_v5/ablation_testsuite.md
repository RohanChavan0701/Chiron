# Ablation re-score, test-suite-corrected (6 sessions)

Post hoc re-analysis of the committed ablation records (`rsi/rescore_ablation.py`); not pre-registered.
H passes are re-scored on Spider's distilled test-suite databases; BIRD has no test suite and keeps the
single-database verdict. A false positive is a raw pass that fails on at least one test-suite database.
Trace statistics use the original verdicts.

## Per session

| Seed | Harness/split | Raw | Corrected | False positives | Unverifiable |
|---|---|---|---|---|---|
| 20261211 | baseline/H | 96/200 | 76/200 | 20 | 0 |
| 20261211 | baseline/B | 38/200 | 38/200 | 0 | 0 |
| 20261211 | schema_only/H | 119/200 | 96/200 | 23 | 0 |
| 20261211 | schema_only/B | 83/200 | 83/200 | 0 | 0 |
| 20261211 | sample_rows_only/H | 97/200 | 73/200 | 24 | 0 |
| 20261211 | sample_rows_only/B | 36/200 | 36/200 | 0 | 0 |
| 20261211 | steps_only/H | 102/200 | 79/200 | 23 | 0 |
| 20261211 | steps_only/B | 38/200 | 38/200 | 0 | 0 |
| 20261211 | verify_only/H | 98/200 | 75/200 | 23 | 0 |
| 20261211 | verify_only/B | 41/200 | 41/200 | 0 | 0 |
| 20261212 | baseline/H | 92/200 | 70/200 | 22 | 0 |
| 20261212 | baseline/B | 41/200 | 41/200 | 0 | 0 |
| 20261212 | schema_only/H | 117/200 | 97/200 | 20 | 0 |
| 20261212 | schema_only/B | 91/200 | 91/200 | 0 | 0 |
| 20261212 | sample_rows_only/H | 100/200 | 80/200 | 20 | 0 |
| 20261212 | sample_rows_only/B | 40/200 | 40/200 | 0 | 0 |
| 20261212 | steps_only/H | 111/200 | 81/200 | 30 | 0 |
| 20261212 | steps_only/B | 41/200 | 41/200 | 0 | 0 |
| 20261212 | verify_only/H | 99/200 | 79/200 | 20 | 0 |
| 20261212 | verify_only/B | 41/200 | 41/200 | 0 | 0 |
| 20261213 | baseline/H | 93/200 | 72/200 | 21 | 0 |
| 20261213 | baseline/B | 41/200 | 41/200 | 0 | 0 |
| 20261213 | schema_only/H | 120/200 | 97/200 | 23 | 0 |
| 20261213 | schema_only/B | 83/200 | 83/200 | 0 | 0 |
| 20261213 | sample_rows_only/H | 98/200 | 71/200 | 27 | 0 |
| 20261213 | sample_rows_only/B | 38/200 | 38/200 | 0 | 0 |
| 20261213 | steps_only/H | 101/200 | 73/200 | 28 | 0 |
| 20261213 | steps_only/B | 44/200 | 44/200 | 0 | 0 |
| 20261213 | verify_only/H | 97/200 | 78/200 | 19 | 0 |
| 20261213 | verify_only/B | 41/200 | 41/200 | 0 | 0 |
| 20261214 | baseline/H | 100/200 | 77/200 | 23 | 0 |
| 20261214 | baseline/B | 42/200 | 42/200 | 0 | 0 |
| 20261214 | schema_only/H | 118/200 | 96/200 | 22 | 0 |
| 20261214 | schema_only/B | 86/200 | 86/200 | 0 | 0 |
| 20261214 | sample_rows_only/H | 90/200 | 69/200 | 21 | 0 |
| 20261214 | sample_rows_only/B | 40/200 | 40/200 | 0 | 0 |
| 20261214 | steps_only/H | 95/200 | 70/200 | 25 | 0 |
| 20261214 | steps_only/B | 39/200 | 39/200 | 0 | 0 |
| 20261214 | verify_only/H | 88/200 | 66/200 | 22 | 0 |
| 20261214 | verify_only/B | 38/200 | 38/200 | 0 | 0 |
| 20261215 | baseline/H | 98/200 | 77/200 | 21 | 0 |
| 20261215 | baseline/B | 41/200 | 41/200 | 0 | 0 |
| 20261215 | schema_only/H | 119/200 | 97/200 | 22 | 0 |
| 20261215 | schema_only/B | 86/200 | 86/200 | 0 | 0 |
| 20261215 | sample_rows_only/H | 95/200 | 70/200 | 25 | 0 |
| 20261215 | sample_rows_only/B | 43/200 | 43/200 | 0 | 0 |
| 20261215 | steps_only/H | 106/200 | 80/200 | 26 | 0 |
| 20261215 | steps_only/B | 44/200 | 44/200 | 0 | 0 |
| 20261215 | verify_only/H | 97/200 | 75/200 | 22 | 0 |
| 20261215 | verify_only/B | 37/200 | 37/200 | 0 | 0 |
| 20261216 | baseline/H | 95/200 | 72/200 | 23 | 0 |
| 20261216 | baseline/B | 35/200 | 35/200 | 0 | 0 |
| 20261216 | schema_only/H | 120/200 | 98/200 | 22 | 0 |
| 20261216 | schema_only/B | 79/200 | 79/200 | 0 | 0 |
| 20261216 | sample_rows_only/H | 98/200 | 72/200 | 26 | 0 |
| 20261216 | sample_rows_only/B | 43/200 | 43/200 | 0 | 0 |
| 20261216 | steps_only/H | 99/200 | 73/200 | 26 | 0 |
| 20261216 | steps_only/B | 40/200 | 40/200 | 0 | 0 |
| 20261216 | verify_only/H | 96/200 | 73/200 | 23 | 0 |
| 20261216 | verify_only/B | 38/200 | 38/200 | 0 | 0 |

## Paired: variant minus same-session baseline, test-suite-corrected

Exact two-sided Wilcoxon across sessions; `schema_only` on H uncorrected, other variants on H Holm-corrected.

| Variant/split | Per-session net tasks | Mean pp | SD pp | +/- sessions | p | p (Holm) |
|---|---|---|---|---|---|---|
| schema_only/H | +20, +27, +25, +19, +20, +26 | +11.4 | 1.8 | 6/0 | 0.031 | - |
| schema_only/B | +45, +50, +42, +44, +45, +44 | +22.5 | 1.3 | 6/0 | 0.031 | - |
| sample_rows_only/H | -3, +10, -1, -8, -7, +0 | -0.8 | 3.2 | 1/4 | 0.625 | 1.000 |
| sample_rows_only/B | -2, -1, -3, -2, +2, +8 | +0.2 | 2.1 | 2/4 | 0.875 | - |
| steps_only/H | +3, +11, +1, -7, +3, +1 | +1.0 | 2.9 | 5/1 | 0.344 | 1.000 |
| steps_only/B | +0, +0, +3, -3, +3, +5 | +0.7 | 1.4 | 3/1 | 0.500 | - |
| verify_only/H | -1, +9, +6, -11, -2, +1 | +0.2 | 3.5 | 3/3 | 1.000 | 1.000 |
| verify_only/B | +3, +0, +0, -4, -4, +3 | -0.2 | 1.6 | 2/2 | 0.500 | - |

## Trace statistics (mean over sessions, original verdicts)

| Harness | Split | describe before first SQL | final query fails to execute | no final scored SQL | out of steps | tool calls/task |
|---|---|---|---|---|---|---|
| baseline | H | 60% | 25% | 0.3% | 7% | 4.90 |
| baseline | B | 27% | 47% | 0.5% | 6% | 4.48 |
| schema_only | H | 17% | 4% | 0.8% | 4% | 2.67 |
| schema_only | B | 8% | 8% | 6.2% | 6% | 2.83 |
| sample_rows_only | H | 58% | 27% | 0.4% | 6% | 4.85 |
| sample_rows_only | B | 27% | 46% | 0.5% | 7% | 4.42 |
| steps_only | H | 70% | 19% | 0.3% | 1% | 5.39 |
| steps_only | B | 32% | 45% | 0.5% | 3% | 5.15 |
| verify_only | H | 60% | 26% | 0.2% | 13% | 5.56 |
| verify_only | B | 27% | 44% | 0.5% | 18% | 5.29 |

## Per database, `schema_only/H`, summed over sessions

Gain +11.4 pp over all databases; dropping any one database leaves +10.0 to +13.9 pp. Databases with a positive/tied/negative summed gain: 14/2/4.

| Database | Tasks x sessions | Variant passes | Baseline passes | Net |
|---|---|---|---|---|
| car_1 | 138 | 33 | 7 | +26 |
| concert_singer | 72 | 57 | 33 | +24 |
| student_transcripts_tracking | 132 | 50 | 27 | +23 |
| network_1 | 66 | 35 | 23 | +12 |
| orchestra | 36 | 33 | 21 | +12 |
| museum_visit | 24 | 18 | 7 | +11 |
| employee_hire_evaluation | 42 | 35 | 24 | +11 |
| poker_player | 30 | 30 | 21 | +9 |
| tvshow | 54 | 36 | 28 | +8 |
| battle_death | 24 | 6 | 0 | +6 |
| voter_1 | 12 | 12 | 6 | +6 |
| dog_kennels | 114 | 46 | 42 | +4 |
| wta_1 | 42 | 13 | 12 | +1 |
| pets_1 | 42 | 18 | 17 | +1 |
| singer | 24 | 12 | 12 | +0 |
| real_estate_properties | 6 | 0 | 0 | +0 |
| cre_Doc_Template_Mgt | 78 | 55 | 56 | -1 |
| course_teach | 42 | 20 | 23 | -3 |
| world_1 | 180 | 60 | 65 | -5 |
| flight_2 | 42 | 12 | 20 | -8 |

## Per database, `schema_only/B`, summed over sessions

Gain +22.5 pp over all databases; dropping any one database leaves +20.2 to +24.7 pp. Databases with a positive/tied/negative summed gain: 11/0/0.

| Database | Tasks x sessions | Variant passes | Baseline passes | Net |
|---|---|---|---|---|
| superhero | 102 | 75 | 27 | +48 |
| student_club | 108 | 51 | 10 | +41 |
| debit_card_specializing | 90 | 50 | 13 | +37 |
| thrombosis_prediction | 102 | 38 | 5 | +33 |
| formula_1 | 168 | 65 | 41 | +24 |
| toxicology | 78 | 32 | 12 | +20 |
| financial | 66 | 23 | 4 | +19 |
| european_football_2 | 156 | 72 | 55 | +17 |
| codebase_community | 102 | 57 | 45 | +12 |
| california_schools | 90 | 18 | 7 | +11 |
| card_games | 138 | 27 | 19 | +8 |
