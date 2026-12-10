"""Repeatability check (supervisor point 10): re-send logged prompts and compare the answers.

    python3 src/repeat_check.py --n 5      # writes results/repeat_check.csv

Uses the exact system prompt, user message and options logged in the answers CSV.
Temperature 0 + seed should give identical text; any difference is reported, not hidden.
"""
import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ollama_client import OllamaClient  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def pick(rows: list[dict], n: int) -> list[dict]:
    """Spread the picks across models and conditions: every k-th row."""
    step = max(1, len(rows) // n)
    return rows[::step][:n]


def main(argv=None, client=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5)
    args = ap.parse_args(argv)
    cfg = json.loads((ROOT / "config/mini_study.json").read_text())
    with (ROOT / cfg["answers_csv"]).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    client = client or OllamaClient(cfg["ollama_url"])
    out = []
    for r in pick(rows, args.n):
        msgs = [{"role": "system", "content": r["system_prompt"]},
                {"role": "user", "content": r["user_message"]}]
        resp = client.chat(r["model"], msgs, json.loads(r["options"]))
        again = resp.get("message", {}).get("content", "")
        out.append({"qid": r["qid"], "model": r["model"], "condition": r["condition"],
                    "identical": again == r["answer"], "first": r["answer"], "repeat": again,
                    "repeated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        print(f"{r['qid']} {r['model']} {r['condition']}: {'identical' if out[-1]['identical'] else 'DIFFERENT'}")
    with (ROOT / "results/repeat_check.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{sum(o['identical'] for o in out)}/{len(out)} identical")
    return 0


if __name__ == "__main__":
    sys.exit(main())
