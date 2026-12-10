"""Prompt construction for the mini-study (RQ1).

The date always sits on the first line of the user message, in the same
format, for every condition. Conditions b and c add the gold page section
between the date line and the question. Nothing else differs.
"""
from pathlib import Path

CONTEXT_HEADER = "Information from citizensinformation.ie:"


def build_user_message(question: str, date: str | None, context: str | None) -> str:
    parts = [f"Today's date is {date}."] if date else []
    if context is not None:
        parts.append(f'{CONTEXT_HEADER}\n"""\n{context.strip()}\n"""')
    parts.append(question.strip())
    return "\n\n".join(parts)


def load_context(path: str | Path, base: Path) -> str:
    p = Path(path)
    if not p.is_absolute():
        p = base / p
    return p.read_text(encoding="utf-8")


def build_messages(system_prompt: str, question: str, condition: dict,
                   context_text: str | None) -> list[dict]:
    context = context_text if condition["context"] else None
    if condition["context"] and context_text is None:
        raise ValueError("condition needs a gold section but none was given")
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": build_user_message(question, condition["date"], context)},
    ]
