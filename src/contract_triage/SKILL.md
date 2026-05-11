---
name: contract-triage
description: Use this skill when the user wants to review, triage, or redline a commercial contract (NDA, order form, supplier agreement, MSA, etc.) for an in-house legal team. Triggers on phrases like 'review this contract', 'triage this contract', 'what would we redline here', 'process this contract', or pasting/uploading a contract for legal review. The skill compares each clause to a library of past redlines and proposes specific changes with rationale, fallback positions, and an audit log of every decision.
---

# Contract Triage Skill

Helps a small in-house legal team triage incoming commercial contracts by comparing each clause against a library of past redlines.

## When to invoke

Invoke when the user:

- Pastes contract text and asks for review, triage, or redline suggestions
- Provides a path to a `.txt` contract file in `data/samples/`
- Asks what the legal team would usually do with a given contract

## How it works

Each contract is processed through a 5-stage pipeline:

1. **Split** the contract into numbered clauses
2. **Classify** each clause by type (auto_renewal, indemnity_scope, payment_terms, governing_law, etc.)
3. **Retrieve** similar past redlines from the library at `data/past_redlines.json` using TF-IDF word overlap
4. **Assess confidence** based on match strength:
   - High: boilerplate clauses, auto-pass
   - Medium: known type with strong library match, propose a redline
   - Low: unknown type OR no strong match, escalate to a human without proposing
5. **Draft** a specific redline for medium-confidence clauses, with rationale and fallback position, citing the source card
6. **Log** every decision to `audit_log.jsonl` at the project root for traceability

## How to run

For a contract file on disk:

```bash
python3 src/contract_triage/triage.py path/to/contract.txt
```

If no path is given, the default is `data/samples/sample_2_saas_order_form.txt`.

For contract text pasted directly into the conversation, write it to a temp file first then pass that path.

## Output

A structured summary listing:

- Total clauses processed
- Counts in each confidence tier (auto-passed, redlines proposed, escalated)
- For each proposed redline: replacement text, rationale, fallback position, source card id, match score
- For each escalation: clause type and reason

## Design principles

- **Conservative by design.** When in doubt, escalate rather than guess. The match-score threshold is deliberately set so the system over-escalates rather than under-escalates.
- **Auditable.** Every decision is logged with timestamp, clause, confidence, and source card. Non-negotiable in regulated or sensitive work.
- **No silent failures.** If a clause is novel (not in the library), the system says so and refuses to draft a redline.

## What this skill is NOT

- Not a substitute for human counsel. Every medium-confidence redline is a proposal for human review, not a binding decision.
- Not designed for confidential contracts in production as configured. The deliverable brief flags local/self-hosted model serving as the production move for sensitive document data.
- Not a general-purpose legal assistant. Pattern-matcher for clauses, deliberately scoped tight.

## Dependencies

Python packages listed in `src/contract_triage/requirements.txt`. Requires `ANTHROPIC_API_KEY` available via `.env` or shell environment.
