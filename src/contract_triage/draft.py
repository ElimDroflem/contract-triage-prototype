"""Drafting: decide whether a clause needs a redline, and if so, draft one.

The drafter now returns one of two shapes:
- needs_change: false (clause already matches our standard, auto-pass)
- needs_change: true (clause needs a redline, propose one)
"""

import json
from dotenv import load_dotenv
load_dotenv()

from anthropic import Anthropic

DRAFT_PROMPT = """You are reviewing a clause in a commercial contract and deciding whether it needs a redline.

You have a NEW CLAUSE and a PAST REDLINE the legal team has applied to a similar clause before.

NEW CLAUSE:
{new_clause}

PAST REDLINE FROM OUR LIBRARY:
- Original they fixed (the "bad" pattern): {past_original}
- Their redlined version (our standard position): {past_redlined}
- Their rationale: {past_rationale}
- Their fallback if pushed back: {past_fallback}

Step 1: Decide whether the new clause needs any redline at all.
- If the new clause ALREADY substantively matches the library's redlined version (our standard position) on the load-bearing terms (same numbers, same scope, same protections), set needs_change to false.
- Only set needs_change to true if the new clause meaningfully differs from our standard in a way that requires a fix.
- Do NOT invent new positions. If our standard is 3 years, do not propose 2 years for the sake of proposing something. If our standard is 30 days, do not propose 15 days.

Step 2: If needs_change is true, propose a specific redline by adapting the past redline's approach to the new clause's wording. Change only what's necessary to apply the standard position.

Return your answer as JSON, no markdown fencing, no other text.

If no change is needed:
{{
  "needs_change": false,
  "rationale": "one short sentence explaining why the clause already matches our standard",
  "based_on": "{card_id}"
}}

If a change is needed:
{{
  "needs_change": true,
  "replacement_text": "the proposed redlined version of the new clause",
  "rationale": "one short sentence explaining why the change is needed",
  "fallback_position": "the next position to offer if the counterparty pushes back",
  "based_on": "{card_id}"
}}
"""


def draft_redline(new_clause_text, matched_card):
    """Decide if redline is needed; if so, propose it."""
    client = Anthropic()
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=700,
        messages=[
            {
                "role": "user",
                "content": DRAFT_PROMPT.format(
                    new_clause=new_clause_text,
                    past_original=matched_card["original_text"],
                    past_redlined=matched_card["redlined_text"],
                    past_rationale=matched_card["rationale"],
                    past_fallback=matched_card["fallback_position"],
                    card_id=matched_card["id"],
                ),
            }
        ],
    )
    return json.loads(response.content[0].text.strip())


if __name__ == "__main__":
    from retrieve import find_similar
    # Test the new "needs_change" logic with a clause that already matches our standard
    already_standard = (
        "The receiving party shall maintain the Confidential Information in strict "
        "confidence for a period of three (3) years from the date of disclosure."
    )
    matches = find_similar(already_standard, "confidentiality_term")
    if matches:
        result = draft_redline(already_standard, matches[0]["card"])
        print(json.dumps(result, indent=2))
