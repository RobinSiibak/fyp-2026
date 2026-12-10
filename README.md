# fyp-2026 – Right rate, right date?

NCI BSc (Hons) Data Science – Final Year Project 2026/27 · Robin Siibak (x23404092) · Supervisor: Dr Mohamed Khalafalla Hassan

**Working title:** *Right rate, right date? How local LLMs answer Irish welfare questions while an announced change is pending.*

Between the Budget (6 Oct 2026) and January 2027, many Citizens Information pages show **two figures on one page**: the current rate in the main text and the announced Budget 2027 rate in a "Budget 2027" box. This project measures whether small local LLMs give the rate that applies on the question's date.

> Evaluation only – not advice. For entitlements, use [citizensinformation.ie](https://www.citizensinformation.ie).

## Research questions (re-scoped 1–2 Dec 2026)
| RQ | Question | When |
|---|---|---|
| RQ1 (headline) | Given one citizen page with the current **and** an announced-not-yet-legislated rate, do local models give the rate for the question date – and does stating the date help? (conditions a, b, c + b0 = no date) | Mini-study (mid-point); full study Jan 2027 |
| RQ2 | What is the smallest cue that makes a model answer for Ireland, and does it then apply Irish rules? | Jan 2027 |
| RQ3 | With and without the correct page section, how often would acting on the answer cost the person money or an entitlement (harm 0–3)? | Jan 2027 |

## Status (10 Dec 2026)
- ✅ Two snapshots of citizensinformation.ie (5 Oct pre-Budget: 1,853 pages; 12 Oct post-Budget: 1,856 pages) under written CIB permission (21 Oct)
- ✅ Snapshot comparison: 75 content-changed pages, 59 with a new Budget 2027 box
- ✅ Pilot (13 Oct): 2 models, 46 answers, speeds measured on CPU
- ✅ Re-scope, labelling guide v1, question shortlist, novelty review (Nov–Dec)
- ✅ Mini-study run (9 Dec): 5 Budget-sensitive questions × 2 models × 3 conditions = 30 answers (cut from the planned 10 questions / 60 answers – questions slipped)
- ✅ Added 10 Dec: condition b0 (page section, no date) – 10 answers (a December baseline; re-run after the change in January)
- ✅ Labelling (10 Dec, 40 answers, without the key), script cross-check (`src/score_rate.py`) and repeat check (5/5 identical) – see `results/`
- ⏳ January snapshot + full study

## Layout
| Folder | Contents |
|---|---|
| `src/` | Mini-study runner, template check, labelling sheet, rate scoring, repeat check |
| `src/data_collection/` | Snapshot crawler (`ci_snapshot.py`) and snapshot comparison (`compare_snapshots.py`) |
| `src/pilot/` | October pilot (`pilot_run.py`) and prompt-speed test (`prompt_speed.py`) |
| `data/` | Data notes, licence, snapshot checksums (raw snapshots are not committed) |
| `questions/` | Mini-study questions and checklists |
| `results/` | Model answers (CSV) and labels |
| `docs/` | Decision log (`decisions.md`), roles and AI use (`ai-use.md`) |

## Set-up
- Models via [Ollama](https://ollama.com) on a CPU-only server (i5-12500T, 32 GB): `llama3.1:8b`, `qwen2.5:7b`
- Fixed settings: temperature 0, `num_ctx` 8192, fixed system prompt, token cap 1,024, model digest and `done_reason` saved per answer

## Data licence
Contains Irish Public Sector Data licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) licence.

## AI use
Generative AI (Claude) was used in a supporting role (code, drafting, reviews). Every use is logged and declared in the project's AI declaration.

## Running the mini-study (on mcserver2, inside tmux)
```bash
python3 -m unittest discover tests        # offline tests, no models needed
python3 src/check_template.py             # stop if a model's chat template injects a date
python3 src/run_mini_study.py --dry-run   # read every prompt before spending compute
python3 src/run_mini_study.py             # resumable; writes results/mini_study_answers.csv
python3 src/make_labelling_sheet.py       # shuffled sheet + separate key (key is git-ignored)
# later batch, e.g. only condition b0, with its own IDs:
python3 src/make_labelling_sheet.py --conditions b0 --prefix N --suffix _b0
```
Settings live in `config/mini_study.json`. Standard library only (Python ≥ 3.10).
