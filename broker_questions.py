"""
Broker Questions
================
Generates broker questions FROM detected flags (Section 13). Deterministic
templates keyed to rule name — this is not free-form AI generation, so every
question traces back to an actual detected issue.
"""

from typing import List
from break_the_deal import Flag

QUESTION_TEMPLATES = {
    "expense_anomaly": (
        "Please provide the current insurance premium and full trailing "
        "12-month operating expense detail, including any recent increases "
        "or one-time credits that may understate the run-rate."
    ),
    "aggressive_rent_growth": (
        "What comparable properties and lease trade-out data support the "
        "projected rent growth assumption used in the offering?"
    ),
    "dscr": (
        "Given current DSCR levels, is there flexibility on price or seller "
        "financing to improve debt coverage for the buyer?"
    ),
    "occupancy": (
        "Can you provide a unit-by-unit occupancy and delinquency report for "
        "the trailing 12 months, separating physical vs. economic occupancy?"
    ),
    "exit_cap_compression": (
        "What is the basis for assuming cap-rate compression (or a lower "
        "exit cap than entry cap) over the hold period?"
    ),
    "capex": (
        "Can you provide the property condition assessment / capital needs "
        "report, and trailing 24-month repairs & maintenance detail?"
    ),
}

FALLBACK_QUESTION = "Can you provide additional backup documentation for this line item?"


def generate_broker_questions(flags: List[Flag]) -> List[str]:
    questions = []
    seen = set()
    for f in flags:
        if f.rule in seen:
            continue
        seen.add(f.rule)
        questions.append(QUESTION_TEMPLATES.get(f.rule, FALLBACK_QUESTION))
    return questions
