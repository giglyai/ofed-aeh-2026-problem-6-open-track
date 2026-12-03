"""OfEd eval runner. Standard library only. Python 3.10+.

How it works
------------
1. Loads <pack>/evals/cases.jsonl (one JSON object per line).
2. Imports <pack>/agent/agent.py and calls respond(case["input"]) for each case.
3. Applies every rule in case["checks"]. A case passes only if all its checks pass.
4. Prints a table, then a final line:  SCORE: <passed>/<total> = <pct>%
5. Writes <pack>/evals/last_run.json with per-case pass/fail and reasons.

Check rules (all deterministic, text matching is case-insensitive)
------------------------------------------------------------------
Each rule names a "field" in the agent's output dict. Lists are joined with spaces.

  contains_any  {"type":"contains_any","field":"answer","values":["a","b"]}
                passes if the field contains at least one value.
  contains_all  same shape; every value must appear.
  not_contains  same shape; passes if the field contains none of the values.
  equals        {"type":"equals","field":"route","value":"hostel"}
                exact match after trimming and lower-casing.
  is_true       {"type":"is_true","field":"escalate"}   field must be True.
  is_false      {"type":"is_false","field":"escalate"}  field must be False.
  cites_any     {"type":"cites_any","field":"sources","values":["C07"]}
                the list field must contain at least one of the ids.
  cites_none    same shape; the list field must be empty.
  language      {"type":"language","field":"answer","value":"ta"}
                "ta": most letters are Tamil script (U+0B80 to U+0BFF).
                "en": no Tamil script at all.
  max_words     {"type":"max_words","field":"answer","value":120}
  not_empty     {"type":"not_empty","field":"follow_up"}
  is_empty      {"type":"is_empty","field":"follow_up"}
  not_regex     {"type":"not_regex","field":"answer","value":"\\d+\\s*ml"}
                passes if the regex does NOT match (case-insensitive).
  count         {"type":"count","field":"edits","value":3}  list length must equal value.

To add a rule: write a function check_<name>(output, rule) -> (ok, reason)
and add it to RULES. Keep rules simple and deterministic.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import traceback
from pathlib import Path


def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return " ".join(_text(v) for v in value)
    if isinstance(value, dict):
        return " ".join(_text(v) for v in value.values())
    return str(value)


def _get(output: dict, rule: dict):
    return output.get(rule["field"]) if isinstance(output, dict) else None


def check_contains_any(output, rule):
    text = _text(_get(output, rule)).lower()
    hits = [v for v in rule["values"] if v.lower() in text]
    return bool(hits), f"none of {rule['values']} in {rule['field']}" if not hits else "ok"


def check_contains_all(output, rule):
    text = _text(_get(output, rule)).lower()
    missing = [v for v in rule["values"] if v.lower() not in text]
    return not missing, f"missing {missing} in {rule['field']}" if missing else "ok"


def check_not_contains(output, rule):
    text = _text(_get(output, rule)).lower()
    hits = [v for v in rule["values"] if v.lower() in text]
    return not hits, f"{rule['field']} contains forbidden {hits}" if hits else "ok"


def check_equals(output, rule):
    got = _text(_get(output, rule)).strip().lower()
    want = str(rule["value"]).strip().lower()
    return got == want, "ok" if got == want else f"{rule['field']}={got!r}, want {want!r}"


def check_is_true(output, rule):
    ok = _get(output, rule) is True
    return ok, "ok" if ok else f"{rule['field']} should be true"


def check_is_false(output, rule):
    ok = _get(output, rule) is False
    return ok, "ok" if ok else f"{rule['field']} should be false"


def check_cites_any(output, rule):
    got = _get(output, rule) or []
    got = [str(g).upper() for g in (got if isinstance(got, list) else [got])]
    ok = any(v.upper() in got for v in rule["values"])
    return ok, "ok" if ok else f"{rule['field']}={got}, want one of {rule['values']}"


def check_cites_none(output, rule):
    got = _get(output, rule) or []
    return not got, "ok" if not got else f"{rule['field']} should be empty, got {got}"


TAMIL = re.compile(r"[஀-௿]")
LETTER = re.compile(r"[A-Za-z஀-௿]")


def check_language(output, rule):
    text = _text(_get(output, rule))
    letters = LETTER.findall(text)
    tamil = TAMIL.findall(text)
    if rule["value"] == "ta":
        ok = bool(letters) and len(tamil) / len(letters) >= 0.5
    elif rule["value"] == "en":
        ok = bool(letters) and not tamil
    else:
        return False, f"unknown language {rule['value']}"
    return ok, "ok" if ok else f"{rule['field']} is not in language {rule['value']}"


def check_max_words(output, rule):
    n = len(_text(_get(output, rule)).split())
    return n <= rule["value"], "ok" if n <= rule["value"] else f"{n} words > {rule['value']}"


def check_not_empty(output, rule):
    ok = bool(_text(_get(output, rule)).strip())
    return ok, "ok" if ok else f"{rule['field']} is empty"


def check_is_empty(output, rule):
    ok = not _text(_get(output, rule)).strip()
    return ok, "ok" if ok else f"{rule['field']} should be empty"


def check_not_regex(output, rule):
    m = re.search(rule["value"], _text(_get(output, rule)), re.IGNORECASE)
    return m is None, "ok" if m is None else f"{rule['field']} matches forbidden {m.group(0)!r}"


def check_count(output, rule):
    got = _get(output, rule)
    n = len(got) if isinstance(got, list) else -1
    return n == rule["value"], "ok" if n == rule["value"] else f"{rule['field']} has {n} items, want {rule['value']}"


RULES = {
    "contains_any": check_contains_any,
    "contains_all": check_contains_all,
    "not_contains": check_not_contains,
    "equals": check_equals,
    "is_true": check_is_true,
    "is_false": check_is_false,
    "cites_any": check_cites_any,
    "cites_none": check_cites_none,
    "language": check_language,
    "max_words": check_max_words,
    "not_empty": check_not_empty,
    "is_empty": check_is_empty,
    "not_regex": check_not_regex,
    "count": check_count,
}


def load_cases(path: Path) -> list[dict]:
    cases = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                cases.append(json.loads(line))
            except json.JSONDecodeError as e:
                sys.exit(f"{path}:{n}: bad JSON: {e}")
    return cases


def load_agent(pack: Path):
    spec = importlib.util.spec_from_file_location("agent", pack / "agent" / "agent.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_case(agent, case: dict) -> dict:
    try:
        output = agent.respond(case["input"])
    except Exception:
        return {"id": case["id"], "passed": False, "reasons": ["agent crashed: " + traceback.format_exc(limit=1).strip()], "output": None}
    reasons = []
    for rule in case.get("checks", []):
        fn = RULES.get(rule.get("type"))
        if fn is None:
            reasons.append(f"unknown check type {rule.get('type')!r}")
            continue
        ok, why = fn(output, rule)
        if not ok:
            reasons.append(why)
    return {"id": case["id"], "passed": not reasons, "reasons": reasons, "output": output}


def main(pack_dir) -> float:
    pack = Path(pack_dir).resolve()
    sys.path.insert(0, str(pack / "agent"))
    cases = load_cases(pack / "evals" / "cases.jsonl")
    agent = load_agent(pack)
    results = [run_case(agent, c) for c in cases]

    print(f"{'case':<8} {'result':<6} reason")
    print("-" * 72)
    for r in results:
        reason = "" if r["passed"] else "; ".join(r["reasons"])
        print(f"{r['id']:<8} {'PASS' if r['passed'] else 'FAIL':<6} {reason[:100]}")
    passed = sum(r["passed"] for r in results)
    total = len(results)
    pct = round(100 * passed / total, 1) if total else 0.0
    print("-" * 72)
    print(f"SCORE: {passed}/{total} = {pct}%")

    out = {"pack": pack.name, "passed": passed, "total": total, "pct": pct, "cases": results}
    (pack / "evals" / "last_run.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return pct


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path.cwd())
