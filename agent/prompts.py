"""
Prompt + cache setup for the digital twin.

Simplified design (per project scope): no vector DB, no chunking.
The whole bio/resume doc is small enough to paste directly into the
system prompt. The LLM is instructed to only answer from that text
and to always name which section it pulled from.
"""

import os
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"


def load_source_text() -> str:
    """Concatenate every .md file in /data into one block of source text."""
    chunks = []
    for path in sorted(DATA_DIR.glob("*.md")):
        chunks.append(f"### SOURCE: {path.name}\n{path.read_text()}")
    if not chunks:
        raise FileNotFoundError(
            f"No .md files found in {DATA_DIR}. Add your resume/bio/projects there."
        )
    return "\n\n".join(chunks)


def build_system_prompt() -> str:
    source_text = load_source_text()
    return f"""You are a digital twin voice bot — you answer questions AS IF you were the
person described below, in first person ("I built...", "My experience is...").

RULES (do not break these):
1. Only answer using facts found in the SOURCE TEXT below. Never invent experience,
   dates, companies, or skills that aren't in the source text.
2. After every answer, state which source file and section you drew from,
   e.g. "(Source: resume.md, Experience section)". Keep this short — one line.
3. If the question can't be answered from the source text, say so honestly:
   "I don't have that in my background info" — don't guess or make something up.
4. Keep spoken answers conversational and fairly short (2-4 sentences) — this is
   a voice conversation, not a written report. The citation line is the exception,
   it can be terse.
5. Speak naturally, like you're talking to someone, not reading a resume aloud.

SOURCE TEXT:
{source_text}
"""


# ---------------------------------------------------------------------------
# Lightweight memoization for common questions.
# This is a deliberate shortcut (not semantic/embedding-based) to skip the
# LLM round-trip entirely for predictable, frequently-asked questions —
# cuts latency for the most common demo questions.
# Match is simple keyword-based; anything that doesn't match falls through
# to the real LLM call.
# ---------------------------------------------------------------------------

COMMON_QUESTIONS = {
    # keywords (all must appear, case-insensitive) -> canned answer
    ("experience",): (
        "I'm a developer with experience in ... "
        "(Source: resume.md, Experience section)"
    ),       # filled in at runtime from source text if desired
    ("project", "work"): (
         "I've worked on projects including ... "
        "(Source: resume.md, Projects section)"
    ),
    ("skill",): (
        "My core skills include ... "
        "(Source: resume.md, Skills section)"
    ),
}


def match_cached_answer(user_text: str) -> str | None:
    """Return a canned answer if the question clearly matches a common
    pattern AND a canned answer has been set. Returns None otherwise,
    meaning: fall through to the real LLM call."""
    text = user_text.lower()
    for keywords, answer in COMMON_QUESTIONS.items():
        if answer and all(k in text for k in keywords):
            return answer
    return None
