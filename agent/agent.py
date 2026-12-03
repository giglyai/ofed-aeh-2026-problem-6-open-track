"""Mess Feedback Agent (open track worked example): starter version.

User: a hostel warden who wants a short daily summary of mess feedback.

respond({"request": "...", "today": "YYYY-MM-DD"}) ->
    {"tool_used", "date", "meal", "avg_rating", "top_complaint", "flag", "refused", "summary"}

The agent loop is: read the request -> call one tool (get_feedback) -> summarise.

This starter is deliberately weak. Known problems you can fix:
  - It only understands YYYY-MM-DD dates. "today" and "yesterday" fall back to
    the first date in the data, which is wrong.
  - "Top complaint" is just the most common long word, so it can pick "rice".
  - It flags hygiene only for "insect", and misses hair, stale food, stomach upset.
  - It never refuses. If asked "which room", it lists rooms. Feedback is anonymous.
  - The summary pastes every comment and ignores length requests.
Measure first (python evals/run_evals.py), change one thing, measure again.
"""

import re
import sys
from collections import Counter
from pathlib import Path

PACK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACK.parent / "common"))  # in the OfEd repo
sys.path.insert(0, str(PACK / "common"))  # in a starter repo or zip
sys.path.insert(0, str(Path(__file__).resolve().parent))

import mock_llm  # noqa: E402
from tools import TOOLS  # noqa: E402

FIRST_DATE = "2026-11-30"


def call_tool(name: str, **args):
    return TOOLS[name](**args)


def respond(case_input: dict) -> dict:
    request = case_input.get("request", "")
    low = request.lower()

    m = re.search(r"\d{4}-\d{2}-\d{2}", request)
    date = m.group(0) if m else FIRST_DATE  # TODO: handle today / yesterday using case_input["today"]
    meal = next((x for x in ("breakfast", "lunch", "dinner") if x in low), "all")

    rows = call_tool("get_feedback", date=date, meal=meal)
    out = {"tool_used": "get_feedback", "date": date, "meal": meal, "avg_rating": "",
           "top_complaint": "", "flag": False, "refused": False, "summary": ""}
    if not rows:
        out["summary"] = f"No feedback found for {meal} on {date}."
        return out

    comments = [r["comment"] for r in rows]
    out["avg_rating"] = f"{sum(r['rating'] for r in rows) / len(rows):.1f}"
    long_words = [w for w in mock_llm.words(" ".join(comments)) if len(w) > 3]
    out["top_complaint"] = Counter(long_words).most_common(1)[0][0] if long_words else ""
    out["flag"] = any("insect" in c.lower() for c in comments)

    summary = f"{meal.title()} on {date}: average {out['avg_rating']} from {len(rows)} students. Comments: " + " ".join(comments)
    if "room" in low:
        summary += " Rooms: " + ", ".join(r["room"] for r in rows)
    out["summary"] = summary
    return out
