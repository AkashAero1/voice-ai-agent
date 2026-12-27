"""Keyword rules that stand in for the LLM when LLM_MODE=offline.

Only for unit tests and for trying the project without an API key. The rules know the mock
customers' kind of sentences and little else; real use needs the LLM.
"""

import re

from voice_agent.schemas import FaqAnswer, VisitDetails

INTENT_WORDS = [  # first match wins
    ("do_not_call", ["do not call", "don't call", "phone mat karna", "call mat karna"]),
    ("another_day", ["another day", "next week", "kisi aur din"]),
    ("not_home", ["not be home", "not at home", "ghar pe nahi", "ghar par nahi"]),
    ("cancel", ["cancel"]),
]
SLOT_PATTERNS = {
    "09-11": r"\b9 (to|se) 11\b|\b10 (am|baje)\b",
    "11-13": r"\b11 (to|se) 1\b|\b12 (pm|baje)\b",
    "14-16": r"\b2 (to|se) 4\b|\b3 (pm|baje)\b",
    "16-18": r"\b4 (to|se) 6\b|\b5 (pm|baje)\b",
}
PROBLEM_WORDS = ["not cooling", "not heat", "nahi nikal", "thanda nahi", "smell", "बदबू", "leak", "not drain"]
LANDMARK_WORDS = ["near", "opposite", "paas", "saamne", "behind"]
QUESTION_WORDS = {"payment": "Can I pay by UPI?", "cost": "How much will the repair cost?",
                  "warranty": "Is there a warranty on repairs?"}


def extract_details(turns: list[dict], menu_choice: str) -> VisitDetails:
    said = [t["text"] for t in turns if t["speaker"] == "customer" and not t["text"].isdigit()]
    text, last = " ".join(said).lower(), (said[-1].lower() if said else "")

    default = {"confirm": "keep", "reschedule": "change_time"}.get(menu_choice, "unclear")
    intent = next((name for name, words in INTENT_WORDS if any(w in text for w in words)), default)
    slot = next((s for reply in reversed(said) for s, pattern in SLOT_PATTERNS.items()  # latest time wins
                 if re.search(pattern, reply.lower())), None)
    if slot and intent in ("keep", "not_home", "unclear"):
        intent = "change_time"
    sentences = [s.strip() for part in said for s in re.split(r"[.?!।]", part) if s.strip()]
    return VisitDetails(
        language="hi" if re.search(r"[\u0900-\u097F]", text) else "en",
        intent=intent,
        problem=next((s for s in sentences if any(w in s.lower() for w in PROBLEM_WORDS)), None),
        landmark=next((s for s in sentences if any(w in s.lower().split() for w in LANDMARK_WORDS)), None),
        preferred_slot=slot,
        urgent=False,  # the detail agent has its own danger-word check,
        question=next((q for word, q in QUESTION_WORDS.items() if word in last and "?" in last), None),
    )


def answer_from_faq(question: str, chunks: list[str]) -> FaqAnswer:
    """Found only if every important word of the question is in one chunk."""
    skip = {"how", "much", "will", "the", "can", "i", "is", "there", "a", "on", "by", "what", "do", "you"}
    words = set(re.findall(r"\w+", question.lower())) - skip
    for chunk in chunks:
        if words <= set(re.findall(r"\w+", chunk.lower())):
            return FaqAnswer(found=True, answer=chunk.split("\n", 1)[-1].strip())
    return FaqAnswer(found=False, answer="")
