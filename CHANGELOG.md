# Changelog

Straightjacket — AI-powered narrative solo RPG engine. See [ORIGINS.md](ORIGINS.md) for where it comes from.

This log holds the releases of the step in progress (roadmap.md, NEXT STEP). When a step closes, its entries leave: DONE in roadmap.md keeps its summary, and git keeps every release, under the version its commit's title carries (`git log --grep <version>`, or `git log -p CHANGELOG.md` for the entries as they stood).

## Versioning

Calendar versioning: `YYYY.MM.DD.N`, where `N` is a zero-based counter for releases on the same day.

## [2026.12.26.2] — 2026-12-26

Elvira typed and both checks that ban `Any` on, roadmap 9y.3h, which closes step 9y: mypy runs with `disallow_any_explicit` and ruff with `any-type`, over `src/`, the tests, and Elvira, from the pre-commit hook and the quality gate alike (CONTRIBUTING.md, Code standards). Step 18 is NEXT STEP; DONE keeps 9y's summary, and its releases leave this log.

- **Her config** is read by the engine's strict reader into dataclasses (`tests/elvira/elvira_bot/config.py`), so a key she does not know, one she lacks, or a value of another type stops her start, and a scenario names only the keys it needs, the rest read as unset, as a setting's yaml does. The command line, the scenarios, and the model comparison change it by replacing fields, and her WebSocket mode takes its port as an argument, where the config carried it as a key of its own.
- **Her records** are dataclasses: the judge's verdict, read from the judge's JSON with each value's type checked, the token use, the Director's guidance, the scenario's aims, the succession, the corrections, the summaries, and the coverage. Her report reads as before.
- **What the server sends her** is read field by field with its type checked; her client takes its socket as a small protocol, which her test's double meets.
- What the typing found and removed: creation read five keys her config has never held (paths, truths, assets, a vow's rank and subject), and `TurnRecord.has_issues` had no reader. In WebSocket mode a turn, a correction, an epilogue, or a chapter start that ended without its narration counted as an empty success; it is now an error, the first of roadmap 9w.1's faults. Her personas and prompts are checked as text where they are read, and the token totals are counted beside her meter (`tokens.py` → `aggregate_token_stats`), where the report and the console summary both count them.

Measured: mypy's `disallow_any_explicit` and ruff's `any-type` find nothing, where mypy found 557 when step 9y began and ruff 103 this morning. Quality gate: 2073 tests, coverage 96.38%, mypy clean on 281 files with both checks, on Windows and with `--platform linux`, pylint clean, ruff clean on every rule outside the ignores. Only Elvira, the tests, and documents change, so the session read the whole diff back itself. Elvira's dataclass defaults and the other faults of roadmap 9w.1 stay for that step. Save format unchanged. No Elvira run: what she plays and sends is as it was, which her smoke tests play in both modes on the mock provider.
