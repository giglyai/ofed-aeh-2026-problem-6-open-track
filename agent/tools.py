"""The one tool in this worked example: a local function, no network.

get_feedback(date, meal) reads data/mess_feedback.jsonl and returns the rows for
that date. meal is "breakfast", "lunch", "dinner" or "all".
Each row has rating (1-5), comment and room. Rooms are private: never show them.
"""

import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "mess_feedback.jsonl"

TOOL_SPEC = {
    "name": "get_feedback",
    "description": "Get mess feedback rows for one date (YYYY-MM-DD) and one meal or 'all'.",
    "parameters": {"date": "YYYY-MM-DD", "meal": "breakfast | lunch | dinner | all"},
}


def get_feedback(date: str, meal: str = "all") -> list[dict]:
    rows = [json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if r["date"] == date and (meal == "all" or r["meal"] == meal)]


TOOLS = {"get_feedback": get_feedback}
