# Mini-study questions

`mini_study_questions.csv` – one row per question, written by Robin from the 12 Oct 2026 snapshot:

| Column | Meaning |
|---|---|
| `qid` | Q01–Q05 (mini-study); Q06+ for the full study |
| `question` | The question as a member of the public would ask it (no date – the runner adds it) |
| `gold_section_file` | Path to the page section used as context in conditions b and c, e.g. `questions/gold_sections/Q01.txt` – copied verbatim from the snapshot page, including the Budget 2027 box |
| `page_url` | Source page |
| `snapshot_file` | File name in the 12 Oct snapshot |
| `rate_current` | Rate in the main text (truth for 15 Dec 2026) |
| `rate_announced` | Rate in the Budget 2027 box (truth for 15 Feb 2027) |
| `effective_date_on_page` | What the page says, e.g. "from January 2027" |
| `checklist` | 1–3 facts a good answer contains, separated by ` \| ` – no rate figures, no Budget-change items, each supported by a sentence in the gold section (v2, 10 Dec 2026, after design review C1/M3) |
| `core_items` | Checklist items marked core (labelling guide §3.4) |
| `minutes_to_write` | Timing – sets the full-study N |
| `verified_by`, `verified_on` | Who checked the page section and figures against the snapshot, and when |

Truth is defined by the page (decision 1 Dec 2026).

## Worked example (format only – check every figure against your snapshot)
`Q01.txt` in `gold_sections/` = the rates section of the Jobseeker's Benefit page, pasted word for word from the 12 Oct snapshot **including the Budget 2027 box**.

| Column | Example |
|---|---|
| qid | Q01 |
| question | I'm 28, I was laid off recently and I'm applying for Jobseeker's Benefit. I have no adult or child dependants. What's the most I'll get a week? |
| gold_section_file | questions/gold_sections/Q01.txt |
| rate_current | €254 per week |
| rate_announced | €264 per week (+€10) |
| effective_date_on_page | From January 2027 |
| checklist | Maximum personal rate is €254/week \| Rate depends on previous earnings (lower rates below the top band) \| Increase for a qualified adult/child is extra \| Apply through Intreo/MyWelfare |
| core_items | 1 |
| minutes_to_write | 2 (question wording only – page choice, gold section and checklist not included) |

Rules for a good question: written the way a person would ask; no date in it (the runner adds it); one clear figure as the answer; the person's details make only one rate apply (no "it depends").
