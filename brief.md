# Contract Triage Prototype: Design and Decisions

## TL;DR

A working tool that triages inbound commercial contracts for an in-house legal team. For each clause it does one of three things: auto-pass (no action needed), propose a specific redline (here is what we change and why), or escalate to a human (this is novel, you decide). Built as a Claude skill plus a small Python pipeline. Tested on five sample contracts: 97% of decisions correct, zero made-up redlines.

## The problem

A small legal team has a permanent queue of inbound contracts: NDAs, order forms, supplier agreements. End-of-quarter doubles it. 80% of each contract is boilerplate. Most of the other 20% are clauses the team has redlined the same way many times. The senior lawyer's day is spent pattern-matching against memory built up over years. That repeated pattern-matching is what AI is good at.

## What the system does

For each clause it asks three questions in order:

1. What type of clause is this? (auto-renewal? payment terms? indemnity? boilerplate?)
2. Have we seen anything like it before? (search a small library of past redlines)
3. What should we do? (auto-pass, propose a redline, or escalate to a human)

Every decision is written to an audit log with the time, the clause, what we decided, why, and which past example we leaned on. That log is the evidence trail.

The load-bearing piece is the library of past redlines. Without it, the AI is a generic legal assistant guessing. With it, the AI knows what *this* team usually does in *this* situation. That is what makes the output trustworthy.

## What I chose for v1 (and what I chose not to do)

**Built a library of 15 past-redline examples by hand.** Each one has the original "bad" text, the team's standard redline, the reason, and a fallback for when the counterparty pushes back. Production would grow this organically by capturing every accepted redline as a new example.

**Searched the library using word overlap, not embeddings.** Fifteen entries is too small to need anything cleverer. Production would switch to embeddings once the library is in the hundreds.

**Let the drafter say "no change needed."** Most important single design choice in the whole build. Without it, the system hallucinated redlines on clauses that already matched our standard, like proposing 2-year confidentiality terms when our standard is 3 years. With it, the same clauses correctly auto-pass with a clear citation back to the matching library card. This fix took sample 4 from 43% correct to 100% correct.

**Used the Anthropic API for the demo.** Speed and quality. Production would run a self-hosted or local model so sensitive contract data never leaves the customer's network.

**Built it as a Claude skill, not an MCP wrapper.** Faster path to a working demo a reviewer can run. Production would wrap as MCP so the skill works inside any compliant AI client.

**Skipped on purpose: a UI, in-code prompt-injection guards, PDF parsing, RBAC.** All flagged as production work. v1 is scoped to demonstrate the pattern.

## How I would measure success

- **Primary: percentage of contracts processed within the team's SLA.** The point of the tool is queue depth, not algorithm metrics.
- **Percentage of clauses auto-passed.** High means the tool is absorbing the right work.
- **Lawyer hours saved per week** vs pre-deployment baseline.
- **Percentage of AI redlines accepted unmodified.** Low means the library needs richer examples or the drafting prompt needs work.
- **Adoption rate.** A tool nobody uses has zero value.

## Production considerations

These are the things any security-conscious team would have to address before going live.

- **Where the document data lives.** Production should serve a self-hosted or local model. Anthropic API is fine for demos; not fine for confidential contracts.
- **Prompt injection from counterparty documents.** Inbound contracts are untrusted input. A malicious counterparty could embed instructions inside. Required: input checks, schema-validated outputs, human review on anything anomalous.
- **Audit log hardening.** v1 is a flat append-only log file with a defensive reader. Production needs immutable, signed storage and a dashboard for compliance review.
- **Conservative by design.** Over-escalation is safe. Under-escalation is dangerous. Both the match-score threshold and the "no change needed" check are tuned to prefer escalation over guessing. Don't relax this in production.
- **Versioned prompts.** Every prompt change shifts behaviour on every future contract. Production needs prompt version control and the ability to re-run historical contracts under previous versions.

## What I would ask in week 1 if hired

1. What is the contract volume per week, baseline and at peak?
2. Where do the team's past redlines live today: emails, Word templates, SharePoint, someone's head?
3. What is the painful failure mode: queue depth, quality, specific clause types, fast-deal pressure?
4. Who has authority to define "our standard position" on a clause type?
5. What happens after the lawyer accepts a redline: back to sales, back to counterparty, into a CLM?

## Next steps

1. **Dual-comparison retrieval.** Score new clauses against both the library's "bad" original text and the team's standard text. v1 relies on the drafter to catch the "already matches our standard" case; v2 would catch it at retrieval time and save an LLM call.
2. **In-line library capture.** Every accepted, edited, or rejected redline feeds back into the library. The system learns from real use.
3. **Embeddings-based retrieval** once the library exceeds ~100 entries.
4. **MCP wrapper** so the skill works in any compliant AI client.
5. **Prompt-injection defences and structured audit storage** before any production deployment with real contract data.
