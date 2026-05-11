"""Triage orchestrator: read a contract, process clause by clause, output recommendations."""

import json
import re
import sys
from pathlib import Path

from classify import classify
from retrieve import find_similar
from draft import draft_redline
from audit import log_decision

PROPOSE_REDLINE_MIN_SCORE = 0.18

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
CYAN = "\033[36m"


def split_into_clauses(contract_text):
    text = re.sub(r"\[Signature blocks?\].*", "", contract_text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"IN WITNESS WHEREOF.*", "", text, flags=re.DOTALL | re.IGNORECASE)
    lines = text.splitlines()
    clauses = []
    current_num = None
    current_lines = []
    for line in lines:
        m = re.match(r"^(\d+)\.\s+(.+)$", line)
        if m:
            if current_num is not None:
                clauses.append((current_num, "\n".join(current_lines).strip()))
            current_num = m.group(1)
            current_lines = [line]
        else:
            if current_num is not None:
                current_lines.append(line)
    if current_num is not None:
        clauses.append((current_num, "\n".join(current_lines).strip()))
    return clauses


def triage_contract(contract_path):
    contract_name = Path(contract_path).name
    with open(contract_path) as f:
        text = f.read()
    clauses = split_into_clauses(text)
    summary = {
        "contract": contract_name,
        "clauses_total": len(clauses),
        "auto_passed": [],
        "redlines_proposed": [],
        "escalated": [],
    }
    for clause_num, clause_text in clauses:
        clause_type = classify(clause_text)
        if clause_type == "boilerplate":
            decision = {"contract": contract_name, "clause_number": clause_num, "clause_type": "boilerplate", "confidence": "high", "decision": "auto_pass", "reason": "Non-substantive boilerplate."}
            log_decision(decision)
            summary["auto_passed"].append(decision)
            continue
        if clause_type == "unknown":
            decision = {"contract": contract_name, "clause_number": clause_num, "clause_type": "unknown", "confidence": "low", "decision": "escalate", "reason": "Unknown clause type. No library guidance available.", "clause_preview": clause_text.replace(chr(10), " ").strip()[:140]}
            log_decision(decision)
            summary["escalated"].append(decision)
            continue
        matches = find_similar(clause_text, clause_type, top_k=1)
        if not matches or matches[0]["score"] < PROPOSE_REDLINE_MIN_SCORE:
            decision = {"contract": contract_name, "clause_number": clause_num, "clause_type": clause_type, "confidence": "low", "decision": "escalate", "reason": "No strong match in the past-redlines library.", "best_match_score": matches[0]["score"] if matches else 0, "clause_preview": clause_text.replace(chr(10), " ").strip()[:140]}
            log_decision(decision)
            summary["escalated"].append(decision)
            continue
        best = matches[0]
        redline = draft_redline(clause_text, best["card"])
        if not redline.get("needs_change", True):
            standard_matches = find_similar(clause_text, clause_type, top_k=1, against="redlined_text")
            standard_match_score = standard_matches[0]["score"] if standard_matches else 0
            decision = {"contract": contract_name, "clause_number": clause_num, "clause_type": clause_type, "confidence": "high", "decision": "auto_pass", "reason": "Clause already matches our standard position.", "matched_card": best["card"]["id"], "match_score": best["score"], "standard_match_score": standard_match_score, "rationale": redline.get("rationale", "")}
            log_decision(decision)
            summary["auto_passed"].append(decision)
            continue
        decision = {"contract": contract_name, "clause_number": clause_num, "clause_type": clause_type, "confidence": "medium", "decision": "propose_redline", "based_on": best["card"]["id"], "match_score": best["score"], "redline": redline}
        log_decision(decision)
        summary["redlines_proposed"].append(decision)
    return summary


def truncate(text, n):
    text = text.replace("\n", " ").strip()
    return text if len(text) <= n else text[:n] + "..."


def print_summary(summary):
    bar = "─" * 64
    auto = len(summary["auto_passed"])
    redlines = len(summary["redlines_proposed"])
    escalated = len(summary["escalated"])

    print()
    print(bar)
    print(f"  {BOLD}{CYAN}Contract:{RESET} {summary['contract']}")
    print(f"  {DIM}{summary['clauses_total']} clauses processed{RESET}")
    print(bar)
    print()
    print(f"   {BOLD}{GREEN}{auto:2d}{RESET}  {GREEN}auto-passed{RESET}        {DIM}high confidence{RESET}")
    print(f"   {BOLD}{YELLOW}{redlines:2d}{RESET}  {YELLOW}redlines proposed{RESET}  {DIM}medium confidence{RESET}")
    print(f"   {BOLD}{RED}{escalated:2d}{RESET}  {RED}escalated to human{RESET} {DIM}low confidence{RESET}")
    print()

    matches_standard = [a for a in summary["auto_passed"] if a.get("matched_card")]
    boilerplate = [a for a in summary["auto_passed"] if not a.get("matched_card")]

    if matches_standard:
        print(f"{GREEN}{BOLD}  ✓  AUTO-PASSED: matches our standard{RESET}")
        print(f"  {bar}")
        for e in matches_standard:
            print(f"    {BOLD}Clause {e['clause_number']}{RESET}  ({e['clause_type']})")
            print(f"    {DIM}matched {e['matched_card']} (similarity to our standard: {e.get('standard_match_score', 0):.2f}){RESET}")
            print(f"    {DIM}{truncate(e['rationale'], 200)}{RESET}")
            print()

    if boilerplate:
        print(f"{GREEN}{BOLD}  ✓  AUTO-PASSED: non-substantive boilerplate{RESET}")
        print(f"  {bar}")
        for e in boilerplate:
            print(f"    {BOLD}Clause {e['clause_number']}{RESET}  ({e['clause_type']})")
        print()

    if summary["redlines_proposed"]:
        print(f"{YELLOW}{BOLD}  ~  REDLINES PROPOSED{RESET}")
        print(f"  {bar}")
        for e in summary["redlines_proposed"]:
            r = e["redline"]
            print(f"    {BOLD}Clause {e['clause_number']}{RESET}  ({e['clause_type']})")
            print(f"    {DIM}based on {e['based_on']} (score {e['match_score']:.2f}){RESET}")
            print(f"    {BOLD}Why:{RESET}        {truncate(r['rationale'], 180)}")
            print(f"    {BOLD}Proposed:{RESET}   {truncate(r['replacement_text'], 160)}")
            print(f"    {BOLD}Fallback:{RESET}   {truncate(r['fallback_position'], 140)}")
            print()

    if summary["escalated"]:
        print(f"{RED}{BOLD}  ✗  ESCALATED FOR HUMAN REVIEW{RESET}")
        print(f"  {bar}")
        for e in summary["escalated"]:
            print(f"    {BOLD}Clause {e['clause_number']}{RESET}  ({e['clause_type']})")
            preview = e.get('clause_preview', '')
            if preview:
                print(f"    {DIM}\"{preview}...\"{RESET}")
            print(f"    {DIM}reason: {e.get('reason', '')}{RESET}")
            print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        contract_path = Path(__file__).resolve().parents[2] / "data" / "samples" / "sample_2_saas_order_form.txt"
    else:
        contract_path = Path(sys.argv[1])
    summary = triage_contract(contract_path)
    print_summary(summary)
