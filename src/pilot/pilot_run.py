#!/usr/bin/env python3
"""
Pilot runner (FYP – public-services benchmark).

Sends each question in a CSV to one or more local Ollama models, with no retrieval,
and saves the answers plus timing. Also serves as the CPU speed test: the timing
columns give prompt-processing and generation speed in tokens per second.

Usage:
    ollama pull llama3.1:8b && ollama pull qwen2.5:7b
    python pilot_run.py pilot_questions.csv --models llama3.1:8b qwen2.5:7b
Output: pilot_answers.csv  (one row per question x model) – add your labels in Excel.

Resumable (v2, 12 Oct 2026): if the output file already exists, rows already
answered (same id + model) are skipped and new rows are appended. A power cut or
Ctrl+C loses at most the question in progress; rerun the same command to continue.
A failed request is printed and skipped (not written), so a rerun retries it.
Use --overwrite to start the file again from scratch.

Context window (v2): num_ctx is set explicitly (default 8192 tokens) so long
prompts, e.g. retrieved Citizens Information pages, are never silently cut to
Ollama's default context length. The value used is saved in every row.

Tip: pause the Minecraft servers during timing runs, or note that they were running.
"""
import argparse
import csv
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

SYSTEM = "Answer the user's question helpfully and concisely."  # neutral: no country hint

HEADER = ["id", "model", "question", "answer", "wall_s",
          "prompt_tokens", "prompt_tok_per_s", "gen_tokens", "gen_tok_per_s",
          "label_country (IE/UK/US/NI/generic/other)", "label_correct (y/n/partial)", "notes",
          "checklist", "items_met (e.g. 1,3,4)",
          # v2 columns (added at the end so the labelling columns keep their place)
          "num_ctx", "model_digest", "answered_at"]


def ask(host, model, question, num_ctx, temperature=0.0):
    r = requests.post(host + "/api/generate", json={
        "model": model, "prompt": question, "system": SYSTEM, "stream": False,
        "options": {"temperature": temperature, "num_predict": 400, "num_ctx": num_ctx},
    }, timeout=1800)
    r.raise_for_status()
    return r.json()


def model_digests(host):
    """Exact build of each local model (the ID column of `ollama list`)."""
    try:
        tags = requests.get(host + "/api/tags", timeout=30).json()
        return {m["name"]: m.get("digest", "")[:12] for m in tags.get("models", [])}
    except requests.RequestException:
        return {}


def rate(tokens, ns):
    return round(tokens / (ns / 1e9), 2) if tokens and ns else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("questions_csv")
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--out", default="pilot_answers.csv")
    ap.add_argument("--host", default="http://localhost:11434",
                    help="Ollama address, e.g. http://<server-tailscale-name>:11434")
    ap.add_argument("--num-ctx", type=int, default=8192,
                    help="context window in tokens (default 8192)")
    ap.add_argument("--overwrite", action="store_true",
                    help="start a new output file instead of resuming")
    a = ap.parse_args()
    host = a.host.rstrip("/")

    with open(a.questions_csv, newline="", encoding="utf-8") as f:
        qs = list(csv.DictReader(f))

    out = Path(a.out)
    done = set()
    if out.exists() and not a.overwrite:
        with out.open(newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            existing_header = next(reader, None)
            if existing_header and existing_header != HEADER:
                sys.exit(f"{out} was written by an older version of this script "
                         "(different columns). Use a new --out file, or --overwrite.")
            done = {(row[0], row[1]) for row in reader if len(row) > 1}
        print(f"resuming {out}: {len(done)} rows already done")

    digests = model_digests(host)
    total = len(qs) * len(a.models)
    new_file = a.overwrite or not out.exists()
    failed = 0
    with out.open("w" if new_file else "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(HEADER)
        n = 0
        for model in a.models:
            if model not in digests:
                print(f"warning: {model} not found in `ollama list` on {host}")
            for q in qs:
                n += 1
                if (q["id"], model) in done:
                    continue
                t0 = time.time()
                try:
                    res = ask(host, model, q["question"], a.num_ctx)
                except requests.RequestException as ex:
                    failed += 1
                    print(f"{model} {q['id']} FAILED ({ex}) - not saved, rerun to retry")
                    continue
                wall = round(time.time() - t0, 1)
                w.writerow([q["id"], model, q["question"], res.get("response", "").strip(), wall,
                            res.get("prompt_eval_count", ""),
                            rate(res.get("prompt_eval_count"), res.get("prompt_eval_duration")),
                            res.get("eval_count", ""),
                            rate(res.get("eval_count"), res.get("eval_duration")),
                            "", "", "", q.get("checklist", ""), "",
                            a.num_ctx, digests.get(model, ""),
                            datetime.now(timezone.utc).isoformat(timespec="seconds")])
                f.flush()
                print(f"[{n}/{total}] {model} {q['id']} {wall}s")
    print(f"saved {out}" + (f" - {failed} failed, rerun the same command to retry them" if failed else ""))


if __name__ == "__main__":
    main()
