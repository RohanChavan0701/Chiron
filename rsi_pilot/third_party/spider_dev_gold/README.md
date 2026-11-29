# Spider dev gold queries with database ids

`gold_example.txt`: 1,034 lines, one per Spider dev question in dev.json order, `<gold SQL>\t<db_id>`.
Copied unchanged on 2026-11-29 from
https://raw.githubusercontent.com/taoyds/spider/master/evaluation_examples/gold_example.txt
(Yu et al., 2018, "Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain
Semantic Parsing and Text-to-SQL Task", EMNLP). Spider is released under CC BY-SA 4.0; this
file is redistributed under that licence with attribution. SHA-256 in `SHA256`.

Why it is here: the ablation records (`runs_v5/s*/ablation/*_H.json`) name tasks `spider_dev_<i>`
by position in dev.json but do not store the database id or gold SQL. This file supplies both, so
the per-database breakdown and the test-suite re-score (`rsi/rescore_ablation.py --gold-file`)
reproduce from the repository plus the test-suite databases, without the full Spider release.
Consistency check used before vendoring: the 200 held-out tasks map to exactly 20 databases, and
the per-database breakdown computed from it matched an independent join done from dev.json.
