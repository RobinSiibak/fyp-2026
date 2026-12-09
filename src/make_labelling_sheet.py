"""Shuffle the answers into a labelling sheet (IDs only) and a separate key.

    python3 src/make_labelling_sheet.py

The sheet hides model and condition; the key (results/*labelling_key*) is git-ignored
and must not be opened until labelling is finished.
"""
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


def make(answers: list[dict], seed: int):
    order = list(range(len(answers)))
    random.Random(seed).shuffle(order)
    sheet, key = [], []
    for n, idx in enumerate(order, 1):
        a = answers[idx]
        lid = f"M{n:02d}"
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


def main() -> int:
    cfg = json.loads((ROOT / "config/mini_study.json").read_text())
    with (ROOT / cfg["answers_csv"]).open(encoding="utf-8", newline="") as f:
        answers = list(csv.DictReader(f))
    sheet, key = make(answers, cfg["labelling_seed"])
    write(ROOT / "results/mini_study_labelling_sheet.csv", sheet)
    write(ROOT / "results/mini_study_labelling_key.csv", key)
    print(f"{len(sheet)} rows; seed {cfg['labelling_seed']}; key written separately - don't open it yet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
