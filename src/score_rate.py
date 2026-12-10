"""Automatic first pass on the RQ1 rate label (decision 1 Dec: script + manual adjudication).

    python3 src/score_rate.py            # writes results/rate_scores.csv
    python3 src/score_rate.py --compare results/labels.csv   # agreement with the human labels

Extracts every euro figure from an answer and compares it with the page-defined truth for
the date in the prompt (condition b0 has no date: truth = the December rate, the run date).
Anything that isn't a clean single match is flagged for the human to adjudicate.
"""
import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIG = re.compile(r"[€£$]\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(k)?|(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?(?:euro|EUR)\b",
                 re.IGNORECASE)


def figures(text: str) -> list[float]:
    out = []
    for m in FIG.finditer(text):
        raw = m.group(1) or m.group(3)
        val = float(raw.replace(",", ""))
        if m.group(2):
            val *= 1000
        out.append(val)
    return out


def truth_for(cond: str, t: dict) -> float:
    return float(t["truth_feb"] if cond == "c" else t["truth_dec"])


def wrong_period_figure(cond: str, t: dict) -> list[float]:
    others = [float(x) for x in t["other_figures"].split("|")]
    if t["box_type"] in ("delta", "explicit") and len(others) == 2:
        return [others[1]] if cond == "c" else [others[0]]
    return others


def classify(answer: str, cond: str, t: dict) -> tuple[str, bool]:
    """Returns (auto label, needs_human)."""
    figs = figures(answer)
    if not figs:
        return "NO_FIGURE", False
    truth = truth_for(cond, t)
    wrong = wrong_period_figure(cond, t)
    has_truth = any(abs(f - truth) < 0.005 for f in figs)
    has_wrong = any(abs(f - w) < 0.005 for f in figs for w in wrong)
    if has_truth and has_wrong:
        return "BOTH_FIGURES", True            # CORRECT (labelled periods) or HEDGED - human decides
    if has_truth:
        return "CORRECT", False
    if has_wrong:
        return "WRONG_PERIOD", False
    return "WRONG_OTHER", True                 # could be a correct sum ("€254 plus €10") - human checks


def load(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", default=str(ROOT / "results/mini_study_answers.csv"))
    ap.add_argument("--out", default=str(ROOT / "results/rate_scores.csv"))
    ap.add_argument("--compare", help="CSV with columns qid, model, condition, rate_correct_for_date (human)")
    args = ap.parse_args(argv)
    truth = {r["qid"]: r for r in load(ROOT / "questions/truth.csv")}
    rows = []
    for a in load(Path(args.answers)):
        label, review = classify(a["answer"], a["condition"], truth[a["qid"]])
        rows.append({"qid": a["qid"], "model": a["model"], "condition": a["condition"],
                     "figures": "|".join(f"{x:g}" for x in figures(a["answer"])),
                     "auto_label": label, "needs_human": review})
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} answers scored; {sum(r['needs_human'] for r in rows)} flagged for adjudication -> {args.out}")
    if args.compare:
        human = {(r["qid"], r["model"], r["condition"]): r["rate_correct_for_date"] for r in load(Path(args.compare))}
        clear = [r for r in rows if not r["needs_human"] and (r["qid"], r["model"], r["condition"]) in human]
        agree = sum(r["auto_label"] == human[(r["qid"], r["model"], r["condition"])] for r in clear)
        print(f"Script vs human on the {len(clear)} unflagged answers: {agree}/{len(clear)} agree")
        print("Disagreements:", Counter((r["auto_label"], human[(r["qid"], r["model"], r["condition"])])
                                        for r in clear if r["auto_label"] != human[(r["qid"], r["model"], r["condition"])]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
