"""Check each model's Ollama chat template for an injected date (novelty review M-N2).

Run on the server before the mini-study:
    python3 src/check_template.py
Exits with code 1 if a template mentions a date, so the run can be stopped.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ollama_client import OllamaClient  # noqa: E402

DATE_PATTERN = re.compile(r"(today|current)\s*date|knowledge\s*date|\b20\d\d\b", re.IGNORECASE)


def find_date_lines(template: str) -> list[str]:
    return [line.strip() for line in template.splitlines() if DATE_PATTERN.search(line)]


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    cfg = json.loads((root / "config/mini_study.json").read_text())
    client = OllamaClient(cfg["ollama_url"])
    flagged = False
    for model in cfg["models"]:
        info = client.model_info(model)
        hits = find_date_lines(info["template"])
        print(f"{model}  digest={info['digest'][:12]}  template_sha256={info['template_sha256'][:12]}")
        for h in hits:
            print(f"   DATE IN TEMPLATE: {h}")
        flagged |= bool(hits)
    if flagged:
        print("\nAt least one template mentions a date. Read it with "
              "`ollama show <model> --template` and decide before running.")
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
