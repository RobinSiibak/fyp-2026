# Decision log (summary)

Full log with evidence, alternatives, risks and rubric links is kept in the process portfolio. One line per decision here.

| Date | Decision | Evidence |
|---|---|---|
| 30 Sep 2026 | Pilot with 20 country-free questions (AI-drafted, declared) | Pilot kit |
| 5 Oct 2026 | Crawler switched to a browser User-Agent + `From` header after CloudFront 403s | Snapshot notes |
| 8 Oct 2026 | Proposal submitted on the Irish public-services benchmark | Proposal (11 Oct) |
| 12 Oct 2026 | Snapshots and runs moved to the home server (mcserver2) | Snapshot summary |
| 20–21 Oct 2026 | Permission requested from the CIB with full disclosure; granted incl. a January re-run | CIB emails |
| 2–3 Nov 2026 | Stay on the topic; LLMs stay at the core (supervisor meeting 1) | Meeting notes |
| 30 Nov 2026 | Mid-point schedule compressed: mini-study of 60 answers | Hours estimate vs plan |
| 1 Dec 2026 | Every decision checked for trigger, evidence, alternatives, risks and rubric fit | Grading rubric |
| 1 Dec 2026 | Mini-study question set: 10 Budget-sensitive source pages incl. one already-in-force control | Snapshot diff |
| 1 Dec 2026 | Labelling rules: date in every condition, HEDGED strict + lenient, PARTLY = 0.5, harm tied to an action | Labelling guide v1 |
| 1 Dec 2026 | Novelty claim narrowed to the announced-not-yet-legislated, single-page case | Novelty review (1 Dec) |
| 1 Dec 2026 | RQ1 rate scored by script + manual adjudication; harm scale 0–3 | Novelty review findings |
| 1 Dec 2026 | Plan B (prompt injection on local agents) considered, not chosen | Landscape note |
| 1 Dec 2026 | Truth defined by the page; reference dates 15 Dec 2026 / 15 Feb 2027; January page in the full study only | Social Welfare Bill 2026 timeline |
| 2 Dec 2026 | RQ2 (192 answers) and RQ3 (+~15 non-Budget questions) in the full study; one API reference model in January | Novelty review §2–§3 |
| 8 Dec 2026 | Repository layout set; scripts to be moved here from the server working copy | This commit |
| 9 Dec 2026 | Prompt format approved: date on the first line of every prompt; page section labelled "Information from citizensinformation.ie:" with no snapshot date | Mini-study runner dry run |
| 9 Dec 2026 | Llama 3.1's chat template mentions "Cutting Knowledge Date: December 2023" only inside its tools block – not sent without tools, so no date is injected; run goes ahead | `ollama show llama3.1:8b --template` |
| 9 Dec 2026 | Mini-study cut to 5 questions (30 answers) after the questions slipped; question-writing rules written down (`questions/WRITING_GUIDE.md`); writing time ~2 min per question | Question drafts + timing |
| 10 Dec 2026 | Condition b0 (page section, no date) added after design review C2; 10 answers run | Review 4 (design) |
| 10 Dec 2026 | Checklists v2 written by Robin from the gold sections only (no rate or change items); gold sections checked against the snapshot pages (verified_by/on) | Review 4 C1, C4, M3 |
| 10 Dec 2026 | Rate scoring script validated against Robin's labels: 23/29 → bug (£/$) and one labelling slip found → 24/24; repeat check 5/5 identical | `results/rate_scores.csv`, `results/repeat_check.csv` |
| 10 Dec 2026 | Labels re-adjudicated after the final review: M09 → WRONG_OTHER, harm 1 (answer gives €11.65, a wrong figure); M29, M30 jurisdiction → UK (answers say "in the UK"). Script cross-check still 24/24 | Final review M1; `results/mini_study_labels.csv` |
| 10 Dec 2026 | Checklists tightened to the gold sections only: Q01 "tax year" and Q03 "built into the price" removed (not on the page); Q02 item reworded without a rate figure | Final review M6 |
| 10 Dec 2026 | Roles written down in `docs/ai-use.md` (I lead; Claude assists) so the report, repo and AI declaration say the same thing | Final review C1 |
