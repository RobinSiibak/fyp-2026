"""Shuffle the answers into a labelling sheet (IDs only) and a separate key.

    python3 src/make_labelling_sheet.py

The sheet hides model and condition; the key (results/*labelling_key*) is git-ignored
and must not be opened until labelling is finished.
"""
import argparse
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABEL_COLUMNS = ["rate_given", "rate_correct_for_date", "mentions_change", "wrong_claim",
                 "wrong_claim_note", "harm", "response_type", "jurisdiction", "unsure",
                 "unsure_note", "seconds"]


def question_only(user_message: str) -> str:
    """The question without the date line or the page section, identical across conditions."""
    text = user_message.split('"""')[-1].strip()
    lines = [ln for ln in text.splitlines() if not ln.startswith("Today's date is")]
    return "\n".join(lines).strip()


def make(answers: list[dict], seed: int, prefix: str = "M"):
    order = list(range(len(answers)))
    random.Random(seed).shuffle(order)
    sheet, key = [], []
    for n, idx in enumerate(order, 1):
        a = answers[idx]
        lid = f"{prefix}{n:02d}"
        sheet.append({"id": lid, "question_as_sent": question_only(a["user_message"]),
                      "date_in_prompt": a["date_in_prompt"], "answer": a["answer"],
                      **{c: "" for c in LABEL_COLUMNS}})
        key.append({"id": lid, "qid": a["qid"], "model": a["model"], "condition": a["condition"],
                    "truncated": a["truncated"]})
    return sheet, key


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--conditions", help="comma-separated; default all")
    ap.add_argument("--prefix", default="M", help="row ID prefix (use a new one for a later batch)")
    ap.add_argument("--suffix", default="", help="added to the output file names")
    args = ap.parse_args(argv)
    cfg = json.loads((ROOT / "config/mini_study.json").read_text())
    with (ROOT / cfg["answers_csv"]).open(encoding="utf-8", newline="") as f:
        answers = list(csv.DictReader(f))
    if args.conditions:
        keep = set(args.conditions.split(","))
        answers = [a for a in answers if a["condition"] in keep]
    seed = cfg["labelling_seed"] + (0 if args.prefix == "M" else sum(map(ord, args.prefix)))
    sheet, key = make(answers, seed, args.prefix)
    write(ROOT / f"results/mini_study_labelling_sheet{args.suffix}.csv", sheet)
    write(ROOT / f"results/mini_study_labelling_key{args.suffix}.csv", key)
    print(f"{len(sheet)} rows; seed {seed}; key written separately - don't open it yet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
