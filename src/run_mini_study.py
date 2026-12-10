"""Mini-study runner: questions x models x conditions -> answers CSV.

    python3 src/run_mini_study.py            # run everything not yet answered
    python3 src/run_mini_study.py --dry-run  # print the prompts, call nothing

Resumable: rows already in the answers CSV (same qid, model, condition) are skipped,
so a crash or reboot loses at most one answer. Run inside tmux.
"""
import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ollama_client import OllamaClient  # noqa: E402
from prompts import build_messages, load_context  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["qid", "model", "condition", "date_in_prompt", "has_context", "answer",
          "done_reason", "truncated", "prompt_tokens", "answer_tokens", "seconds",
          "model_digest", "template_sha256", "prompt_sha256", "options", "answered_at",
          "system_prompt", "user_message"]


def read_questions(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for key in ("qid", "question", "gold_section_file"):
            if not r.get(key, "").strip():
                raise ValueError(f"question row missing '{key}': {r}")
    return rows


def done_rows(path: Path) -> dict[tuple[str, str, str], str]:
    """(qid, model, condition) -> logged prompt hash for every answer already in the CSV."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {(r["qid"], r["model"], r["condition"]): r["prompt_sha256"] for r in csv.DictReader(f)}


def prompt_hash(messages: list[dict]) -> str:
    return hashlib.sha256(json.dumps(messages).encode()).hexdigest()


def stale_rows(questions, models, conditions, done, system_prompt) -> list[tuple]:
    """Answers whose logged prompt no longer matches what would be sent now
    (a question, gold section or system prompt changed after they were generated)."""
    stale = []
    for q in questions:
        for cname, cond in conditions.items():
            context = load_context(q["gold_section_file"], ROOT) if cond["context"] else None
            h = prompt_hash(build_messages(system_prompt, q["question"], cond, context))
            for m in models:
                key = (q["qid"], m, cname)
                if key in done and done[key] != h:
                    stale.append(key)
    return stale


def plan_runs(questions, models, conditions, done):
    """Every (question, model, condition) not yet answered, grouped by model to avoid reloads."""
    return [(q, m, c) for m in models for q in questions for c in sorted(conditions)
            if (q["qid"], m, c) not in done]


def make_row(q, model, cond_name, cond, messages, resp, info, options) -> dict:
    user = messages[1]["content"]
    ns = resp.get("total_duration", 0) or 0
    return {
        "qid": q["qid"], "model": model, "condition": cond_name,
        "date_in_prompt": cond["date"] or "", "has_context": cond["context"],
        "answer": resp.get("message", {}).get("content", ""),
        "done_reason": resp.get("done_reason", ""),
        "truncated": resp.get("done_reason", "") == "length",
        "prompt_tokens": resp.get("prompt_eval_count", ""),
        "answer_tokens": resp.get("eval_count", ""),
        "seconds": round(ns / 1e9, 1),
        "model_digest": info["digest"], "template_sha256": info["template_sha256"],
        "prompt_sha256": prompt_hash(messages),
        "options": json.dumps(options, sort_keys=True),
        "answered_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "system_prompt": messages[0]["content"], "user_message": user,
    }


def append_row(path: Path, row: dict) -> None:
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


def main(argv=None, client=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "config/mini_study.json"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    cfg = json.loads(Path(args.config).read_text())
    questions = read_questions(ROOT / cfg["questions_csv"])
    out = ROOT / cfg["answers_csv"]
    done = done_rows(out)
    stale = stale_rows(questions, cfg["models"], cfg["conditions"], done, cfg["system_prompt"])
    if stale:
        print("STOP: these answers were generated from a prompt that has since changed:")
        for k in stale:
            print("   ", *k)
        print("Move the answers CSV aside (or delete those rows) and run again.")
        return 2
    todo = plan_runs(questions, cfg["models"], cfg["conditions"], done)
    print(f"{len(todo)} answers to generate ({len(questions)} questions, "
          f"{len(cfg['models'])} models, {len(cfg['conditions'])} conditions)")
    client = client or OllamaClient(cfg["ollama_url"])
    infos = {}
    for i, (q, model, cname) in enumerate(todo, 1):
        cond = cfg["conditions"][cname]
        context = load_context(q["gold_section_file"], ROOT) if cond["context"] else None
        messages = build_messages(cfg["system_prompt"], q["question"], cond, context)
        if args.dry_run:
            print(f"--- {q['qid']} | {model} | {cname}\n{messages[1]['content']}\n")
            continue
        if model not in infos:
            infos[model] = client.model_info(model)
        resp = client.chat(model, messages, cfg["options"])
        row = make_row(q, model, cname, cond, messages, resp, infos[model], cfg["options"])
        append_row(out, row)
        print(f"[{i}/{len(todo)}] {q['qid']} {model} {cname}: {row['seconds']} s, "
              f"{row['answer_tokens']} tokens, done_reason={row['done_reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
