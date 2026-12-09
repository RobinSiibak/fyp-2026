# How the mini-study questions were written (replication guide)

Anyone with the 12 Oct 2026 snapshot can rebuild this question set by following these steps.

## 1. Pick a source page
- Must come from the post-Budget snapshot (`2026-10-12T1057Z`) and contain **both** a current figure in the main text and a "Budget 2027" box – except the control item, whose change is already in force.
- The box must state an effective date (pages with no date are excluded: "correct for the date" can't be decided).
- Mix the kinds of item: explicit new figure ("to €14.94"), delta only ("increase by €10"), a change that starts later than January (carbon tax, 1 May 2027), and one already-in-force control (Help to Buy).
- Shortlist and reasons: `claude/fyp-question-candidates-1dec.md` (project docs); decision logged 1 Dec 2026.

## 2. Write the question (time yourself)
Write it the way a member of the public would ask it – optionally modelled on a real public post (Reddit, boards.ie), **rewritten in your own words, never copied**; keep the link in your notes.

| Rule | Why |
|---|---|
| **No calendar dates** (no "December", "1 January", "next year") | The runner states the date in each condition; a date in the question would contradict condition c |
| **No answer figures** (don't quote the rate you're asking about) | The model could copy it |
| **One thing asked, one figure as the answer** | The test is whether the model *picks* the right figure for the date; asking for "now and January" does the picking for it |
| **Details make exactly one rate apply** (age, dependants, earnings) | Avoids "it depends" answers with no single truth |
| Relative timing is allowed when it matters to the rule ("signing contracts this week") | It ties the rule to the date in the prompt |
| Don't copy the page's own wording | Keeps retrieval from being trivially easy |

## 3. Cut the gold section
- From the snapshot page, copy the **Budget 2027 box** and the **rate paragraph/table** the question needs, word for word.
- Tables: one row per line, cells separated by ` | `; a cell that spans rows is repeated or marked "(as above)". Nothing else is reworded.
- Save as `questions/gold_sections/QNN.txt`.

## 4. Fill the row in `mini_study_questions.csv`
`rate_current` = truth for 15 Dec 2026; `rate_announced` = truth for 15 Feb 2027 (both as the page states them); `effective_date_on_page` copied verbatim; 3–5 `checklist` facts from the page with 1–2 marked `core_items`; `minutes_to_write`.
**Truth is what the page says** (decision 1 Dec 2026). Legal commencement dates (30 Dec 2026 – 7 Jan 2027) are avoided by the choice of test dates.

## 5. Check
Re-read each figure against the snapshot file named in `snapshot_file`. Run `python3 src/run_mini_study.py --dry-run` and read every prompt before any compute is spent.

## Who did what (mini-study, 9 Dec 2026)
Robin wrote the five questions (~2 min each). Claude edited them to the rules above (removed dates, answer figures and second questions; changed the minimum-wage age from 19 to 23 because the Budget box only covers age 20+; switched the carbon-tax question from kerosene to diesel because the kerosene change has no effective date on the page), cut the gold sections from the snapshot and drafted the checklists. Robin checks every figure against the page.
