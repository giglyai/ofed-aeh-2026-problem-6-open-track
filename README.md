# Problem 6: Open Track (worked example)

OfEd Agent Engineering Hackathon 2026: Data, Evals & Optimisation. Starter pack.

Make your own copy with **Use this template** (top right), keep it public, and run the evals from the repo's top folder. Hackathon page: https://ofed.app/hackathon

## The problem

Bring your own user and problem. This pack is a tiny worked example to copy.

The user: a hostel warden who wants a short daily summary of mess feedback. The
agent reads the warden's request, calls one local tool (`get_feedback`), and
returns the average rating, the main complaint, a hygiene flag and a short
summary. Feedback is anonymous, so the agent must refuse to say which room wrote what.

## What's in the pack

- `data/mess_feedback.jsonl`: 60 synthetic feedback rows (4 days, 3 meals, 5 rows each) with rating, comment and room.
- `agent/tools.py`: the one tool, `get_feedback(date, meal)`, a plain Python function. No network.
- `agent/agent.py`: the starter agent. Reads the request, calls the tool, summarises.
- `evals/cases.jsonl`: 20 cases. Dates, meals, "today" and "yesterday", hygiene flags, privacy refusals, missing data and a length limit.

## How to run

You need Python 3.10 or newer. No packages, no API key, no internet.

```
python evals/run_evals.py
```

Use `python3` if `python` is not found.

It prints one line per case, then `SCORE: <passed>/<total> = <pct>%`.
Details for every case are saved in `evals/last_run.json`.
The starter agent scores **10/20 = 50.0%**. That is your baseline.

The agent uses `common/mock_llm.py`, an offline mock model. To try a real
model, read the `call_llm` adapter at the bottom of that file. It is off unless
you set the environment variables. Real calls may cost money.

## What to change

Start in `agent/agent.py`. The docstring at the top lists its known weaknesses.

- Work out "today" and "yesterday" from `input.today`.
- Find the real complaint ("undercooked"), not the most common word ("rice").
- Flag hair, stale food and stomach upset, not only insects.
- Refuse to name rooms. Keep the summary short when asked.

## Make it yours

Replace the user, the tool and the cases; keep 20+ cases and a checker.

1. Name one real user and one job they do every day. Talk to them if you can.
2. Write the tool your agent needs as a plain function in `agent/tools.py`. Start local. Add a real API later.
3. Write 20 or more cases in `evals/cases.jsonl` before you write the agent. Mix easy cases, edge cases and cases where the agent must refuse or escalate.
4. Use the check types listed at the top of `common/ofed_eval.py`. Add a new one only if you must.
5. Run the evals, write down the baseline, then improve.

## The rule

**If you can't measure it, you didn't improve it.**

- Run the evals before you change anything. Write down the baseline.
- Change one thing at a time. Run the evals again.
- You may add cases. Do not delete or weaken the 20 starter cases.
- The agent must not read label fields (expected verdicts, mistakes, categories) at run time. That is cheating, not improving.
- If you add a check type, add it to `common/ofed_eval.py` and explain it there.

## How to report

Put this at the top of your project README:

```
Baseline: 10/20 = 50.0%  (starter agent)
Improved: <passed>/<total> = <pct>%  (your agent, same 20 cases)
Extra cases: <n> added, <passed>/<n> pass
What changed: <three short lines>
What still fails: <case ids and why>
```

Attach your final `evals/last_run.json`.

## Data note

All data here is synthetic or public. Sources are listed.
- The hostel, rooms and comments are invented.
