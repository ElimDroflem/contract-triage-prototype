# Contract Triage Prototype

A working prototype of an AI system that triages incoming commercial contracts for a small in-house legal team. Each clause is compared against a library of past redlines, and the system recommends one of three actions: auto-pass, propose a specific redline, or escalate to a human.

AI triages incoming contracts into auto-pass / propose redline / escalate. ~6 hours to build, runs locally with an Anthropic API key. Try it on the sample contracts in 5 minutes.

![Triage of a mixed contract showing all three confidence tiers: auto-pass for matched-standard clauses, escalations for novel ones, no hallucinated redlines](screenshots/01_sample_4_three_tiers_in_action.png)


## What this is

Built to absorb a real workflow problem. A small in-house legal team handles a steady stream of low-stakes commercial contracts (NDAs, order forms, supplier agreements). 80% of the work is comparing each new clause to clauses the team has redlined before, applying the same standard position again. This prototype takes the first pass.

Five capabilities composed:

- **Classification.** Detect the type of each clause.
- **Retrieval.** Find similar past redlines using TF-IDF over a JSON corpus.
- **Drafting.** Ask Claude to adapt the past redline to the new clause, or recognise the clause already matches our standard.
- **Decision support.** Stratify confidence into high (auto-pass), medium (propose redline), low (escalate).
- **Audit logging.** Append-only JSONL log of every decision with timestamp, source card citation, confidence, and rationale.

Built as a Claude skill (installable into Claude Desktop) with Python helpers. Anthropic API for classification and drafting. scikit-learn TF-IDF for retrieval. Plain JSON for the past-redlines corpus. Plain JSONL for the audit log.

## What's in this folder

    contract-triage/
    |-- README.md                    you are here
    |-- brief.md                    2-page design and decisions document
    |-- .env.example                 template for your Anthropic API key
    |-- data/
    |   |-- past_redlines.json       15 past-redline cards across 9 clause types
    |   \-- samples/                 5 sample contracts for testing
    |-- src/contract_triage/         the skill itself
    |   |-- SKILL.md                 skill description and trigger phrases
    |   |-- triage.py                orchestrator
    |   |-- classify.py              clause type classifier (Claude Haiku)
    |   |-- retrieve.py              TF-IDF retrieval over past_redlines.json
    |   |-- draft.py                 redline drafter (Claude Sonnet)
    |   |-- audit.py                 audit log writer plus defensive reader
    |   \-- requirements.txt         Python dependencies
    \-- screenshots/                 7 demo screenshots of the tool processing sample contracts

## How to run

Python 3.10+ recommended.

1. Get an Anthropic API key at console.anthropic.com (or use one you already have).

2. Copy the env template and add your key:

        cp .env.example .env
        # edit .env so ANTHROPIC_API_KEY=sk-ant-...

3. Install dependencies:

        pip install -r src/contract_triage/requirements.txt

4. Triage one of the sample contracts:

        python3 src/contract_triage/triage.py data/samples/sample_2_saas_order_form.txt

5. Inspect the audit log:

        python3 src/contract_triage/audit.py --head 3

To install as a Claude Desktop skill, drop the `src/contract_triage/` folder into your Claude skills directory and invoke by asking Claude to triage a contract.

## What you will see

The orchestrator prints a structured summary for each contract:

- Counts in each confidence tier (auto-passed, redlines proposed, escalated).
- Auto-passed clauses, split into those that match our standard (with rationale and library card citation) and those that are non-substantive boilerplate.
- Proposed redlines with replacement text, rationale, fallback position, and the source library card plus match score.
- Escalations with a preview of the clause text and the reason it was sent to a human.

The audit log captures the same decisions as JSON, one record per line, for traceability.

## Design at a glance

Each clause flows through five stages:

1. Classify what type of clause this is.
2. Retrieve similar past redlines from the library.
3. Assess confidence based on classification plus match strength.
4. Draft a redline if medium confidence, or recognise the clause already matches our standard.
5. Log the decision to the audit log.

Conservative by design. When a clause is novel or the classification is uncertain, the system escalates to a human rather than guessing. Over-escalation is safe. Under-escalation is dangerous.

## Production considerations

This is a working v1 prototype, not a production system. Full design rationale in `brief.md`. The key production moves for any security-conscious organisation:

- Local or self-hosted model serving for confidential contract data. Anthropic API is appropriate for this demo. Production sensitive contracts should use a model that runs inside the customer's network.
- Prompt-injection defences for documents from external counterparties.
- Structured audit log in a database with a dashboard, rather than flat JSONL.
- Versioned prompts and standard templates with rollback.
- Embeddings plus vector DB for retrieval at scale. TF-IDF works fine for v1's 15-card library.
- MCP wrapper so the skill becomes invokable from any compliant AI client, not only Claude Desktop.

## Known v1 limitations

- Classification edge cases. A few clause types get mislabelled (for example an NDA's "no licence" boilerplate is sometimes tagged as `ip_licence_back`). The conservative-by-design behaviour routes these to safe escalation. Classification accuracy would be a v2 priority.
- Retrieval is keyword-based. TF-IDF over raw text. Embeddings would handle paraphrased clauses better.
- No chunking. Very long single clauses (rare) would exceed model context. None of the sample contracts hit this.

## Licence

Prototype. Not licensed for commercial use without permission.
