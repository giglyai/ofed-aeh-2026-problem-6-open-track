"""Offline mock "model" for the OfEd hackathon starter packs. Standard library only.

Nothing here calls the internet. The helpers use keyword and word-overlap rules,
so every pack runs with no API key. They are deliberately simple: a real model
(or better rules) should beat them, and your eval score will show it.

Helpers
-------
  words(text)                         lower-case word list (Tamil and Latin)
  retrieve(query, docs, k=1)          rank {id: text} docs by word overlap
  keyword_label(text, labels, default) pick the label whose keywords appear most
  detect_language(text)               "ta" if mostly Tamil script, else "en"
  first_sentences(text, n=2)          first n sentences of a text
  complete(prompt)                    mock completion: echoes the best-matching line
  call_llm(prompt, system="")         OPTIONAL real model call (see bottom)
"""

from __future__ import annotations

import os
import re

STOPWORDS = set(
    "a an the is are was were be to of in on for and or what when where how who why "
    "i my me we our you your it its this that do does did can could will would should "
    "please tell about with from at by as any there their have has get".split()
)

_WORD = re.compile(r"[a-z0-9]+|[஀-௿]+")


def words(text: str) -> list[str]:
    return [w for w in _WORD.findall((text or "").lower()) if w not in STOPWORDS]


def retrieve(query: str, docs: dict[str, str], k: int = 1) -> list[tuple[str, int]]:
    """Return the top-k (doc_id, score) pairs by count of shared words."""
    q = set(words(query))
    scored = [(doc_id, len(q & set(words(text)))) for doc_id, text in docs.items()]
    scored.sort(key=lambda pair: (-pair[1], pair[0]))
    return scored[:k]


def keyword_label(text: str, labels: dict[str, list[str]], default: str = "other") -> str:
    """Pick the label with the most keyword hits (substring match). Ties go to the first label."""
    low = (text or "").lower()
    best, best_hits = default, 0
    for label, keywords in labels.items():
        hits = sum(1 for kw in keywords if kw.lower() in low)
        if hits > best_hits:
            best, best_hits = label, hits
    return best


def detect_language(text: str) -> str:
    letters = re.findall(r"[A-Za-z஀-௿]", text or "")
    tamil = re.findall(r"[஀-௿]", text or "")
    return "ta" if letters and len(tamil) / len(letters) >= 0.5 else "en"


def first_sentences(text: str, n: int = 2) -> str:
    parts = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    return " ".join(parts[:n]).strip()


def complete(prompt: str) -> str:
    """Mock completion. Returns the prompt line that shares most words with the last line.

    This is a stand-in for a model. It does not reason. Replace it, or call call_llm().
    """
    lines = [l for l in (prompt or "").splitlines() if l.strip()]
    if not lines:
        return ""
    question = set(words(lines[-1]))
    best = max(lines[:-1] or lines, key=lambda l: len(question & set(words(l))))
    return best.strip()


# ---------------------------------------------------------------------------
# OPTIONAL: real model adapter. Not used by the starter agents.
# ---------------------------------------------------------------------------
# Set these environment variables to use a hosted model with an
# OpenAI-compatible /chat/completions endpoint:
#   OFED_LLM_URL    full endpoint URL
#   OFED_LLM_KEY    your API key
#   OFED_LLM_MODEL  model name
# Or replace the body with any SDK you like. Import it INSIDE this function,
# so the pack still runs on machines without that package.
# Calls may cost money. Keep your eval set small while you iterate.


def call_llm(prompt: str, system: str = "") -> str:
    url, key, model = os.environ.get("OFED_LLM_URL"), os.environ.get("OFED_LLM_KEY"), os.environ.get("OFED_LLM_MODEL")
    if not (url and key and model):
        return complete(prompt)  # no key set: fall back to the offline mock

    import json
    import urllib.request

    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    body = json.dumps({"model": model, "messages": messages, "temperature": 0}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"]["content"]
