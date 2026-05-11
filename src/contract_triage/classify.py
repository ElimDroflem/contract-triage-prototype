"""Classification: ask Claude what type of clause a piece of text is.

Returns one of our known clause types, 'boilerplate' for clauses we
deliberately skip, or 'unknown' for substantive clauses we have no
library entry for.
"""

from dotenv import load_dotenv
load_dotenv()

from anthropic import Anthropic

KNOWN_CLAUSE_TYPES = [
    "auto_renewal",
    "confidentiality_term",
    "indemnity_scope",
    "indemnity_cap",
    "liability_cap",
    "liability_cap_carveouts",
    "termination_for_convenience",
    "termination_for_cause",
    "ip_ownership",
    "ip_licence_back",
    "payment_terms",
    "late_payment_interest",
    "governing_law",
    "assignment",
    "audit_rights",
]

CLASSIFY_PROMPT = """You are classifying a single clause from a commercial contract.

Pick the best label from this list:
{types}

Special labels:
- "boilerplate" for non-substantive clauses (recitals, signature blocks, definitions, party blocks, generic services descriptions, entire-agreement clauses, exclusions, return-of-materials).
- "unknown" if the clause IS substantive but doesn't fit any label above.

Return ONLY the label, no other text.

Clause:
{clause}
"""


def classify(clause_text):
    """Return a single classification label for the clause."""
    client = Anthropic()
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=20,
        messages=[
            {
                "role": "user",
                "content": CLASSIFY_PROMPT.format(
                    types="\n".join(f"- {t}" for t in KNOWN_CLAUSE_TYPES),
                    clause=clause_text,
                ),
            }
        ],
    )
    return response.content[0].text.strip()


if __name__ == "__main__":
    test_clauses = [
        "This Agreement shall automatically renew for successive twelve (12) month terms unless either party provides written notice of non-renewal at least ninety (90) days prior to the end of the then-current term.",
        "Customer shall pay all undisputed invoices within thirty (30) days of the invoice date.",
        "Vendor shall provide professional consulting services as set out in Statements of Work executed under this Agreement.",
    ]
    for clause in test_clauses:
        print(f"\n{clause[:90]}...")
        print(f"  -> {classify(clause)}")
