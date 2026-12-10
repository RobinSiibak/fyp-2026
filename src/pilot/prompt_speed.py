#!/usr/bin/env python3
"""
Long-prompt speed test (FYP – public-services benchmark).

pilot_run.py prompts are only ~30-80 tokens, too short to measure prompt
processing reliably. Judge calls and retrieval runs send ~800-1,000 tokens
(answer + checklist + instructions, or a retrieved CI page), so this script
times a prompt of that size: about 750 words of the Jobseeker's Benefit page
from the 5 Oct snapshot, plus a short question, with a short reply.

Usage (on mcserver2, after the pilot):
    python3 prompt_speed.py ci_sample_jobseekers_benefit.txt --models llama3.1:8b qwen2.5:7b
Output: results/prompt_speed_<date>.csv  (3 repeats per model; the first call
per model also includes load time, so use the median of repeats 2-3).

Source text: Citizens Information, CC BY 4.0.
"""
import argparse
import csv
import time
from datetime import date
from pathlib import Path

import requests

QUESTION = ("Using only the text above, how many PRSI contributions are needed "
            "to qualify for Jobseeker's Benefit? Answer in one sentence.")


def rate(tokens, ns):
    return round(tokens / (ns / 1e9), 2) if tokens and ns else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text_file")
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--host", default="http://localhost:11434")
    a = ap.parse_args()

    text = Path(a.text_file).read_text(encoding="utf-8")
    prompt = f"{text}\n\n{QUESTION}"
    out = Path("results") / f"prompt_speed_{date.today().isoformat()}.csv"
    out.parent.mkdir(exist_ok=True)

    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "repeat", "wall_s", "load_s", "prompt_tokens",
                    "prompt_tok_per_s", "gen_tokens", "gen_tok_per_s", "answer"])
        for model in a.models:
            for i in range(1, a.repeats + 1):
                t0 = time.time()
                # "[run i]" goes at the START of the prompt so Ollama can't reuse
                # the cached prompt from the previous repeat: every repeat
                # processes the full ~1,000 tokens. The model stays loaded
                # between repeats, so only repeat 1 includes load time.
                r = requests.post(a.host.rstrip("/") + "/api/generate", json={
                    "model": model, "prompt": f"[run {i}]\n{prompt}", "stream": False,
                    "options": {"temperature": 0.0, "num_predict": 60, "num_ctx": 8192},
                }, timeout=1800)
                r.raise_for_status()
                j = r.json()
                wall = round(time.time() - t0, 1)
                row = [model, i, wall, round(j.get("load_duration", 0) / 1e9, 1),
                       j.get("prompt_eval_count", ""),
                       rate(j.get("prompt_eval_count"), j.get("prompt_eval_duration")),
                       j.get("eval_count", ""),
                       rate(j.get("eval_count"), j.get("eval_duration")),
                       j.get("response", "").strip()]
                w.writerow(row)
                f.flush()
                print(f"{model} run {i}: {wall}s, prompt {row[4]} tok @ {row[5]} tok/s, "
                      f"gen {row[6]} tok @ {row[7]} tok/s")
    print(f"saved {out}")


if __name__ == "__main__":
    main()
