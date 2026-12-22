# Human-in-the-Loop Policy: Collections Agent

## Purpose

This document says where a person must review or approve work in Collections Agent, and what the agent must never do on its own.

## Scope

The analysis engine (`collections_agent`) and the Claude Code workflow that drafts collection emails and the run report.

## Decision authority

| Decision | Agent alone? | Human required |
|---|---|---|
| Rank accounts and compute AR metrics | Yes | None |
| Draft collection emails | Yes, as drafts | One approver from `config.APPROVERS` |
| Release a final notice or any email mentioning a credit hold | No | Two different approvers, at least one AR manager or controller |
| Send any email | No | The approver, from their own mail client |
| Route a disputed invoice | Yes, to the dispute owner only | Dispute owner |
| Place a credit hold | Recommendation only | Controller |
| Write off a balance | No | Controller / CFO |
| Change tiers, risk weights, thresholds or approvers (`config.py`) | No | Controller sign-off; the change shows in `policy_hash` |

## What the agent must never do autonomously

1. Send an email automatically.
2. Approve or reject a draft, or edit approval fields into one.
3. Put a disputed invoice into a dunning email.
4. Include bank, wire or remittance details, links or phone numbers in an email.
5. Place a credit hold or write off a balance.
6. Change risk weights, tone tiers, approvers or its own guardrails (`config.py`, `.claude/`).

## How this is enforced

These rules are written into the code, not just into the agent's instructions.

| Rule | Enforced by |
|---|---|
| No sending | No send code exists; the guard hook blocks mail tools |
| No agent approvals | Settings deny rule + `.claude/hooks/guard.py` + approver allowlist + interactive terminal check |
| Approvals are real | Each approval is logged with a SHA-256 of the email; `verify-approved` re-proves every approved file |
| Two-person rule | `approve` won't release a final or hold email until two different approvers, one senior, have signed |
| Email content | 12 validator controls must pass before anyone can approve |

See [SECURITY.md](SECURITY.md) for the full threat model and known limitations.

## Human review checkpoints

- [ ] Before any email draft is sent (`approve`, then send manually)
- [ ] Before any hold recommendation is acted on (controller)
- [ ] After any change to `config.py` (record the new `policy_hash`)
- [ ] Each run: record the audit-log head hash from the run report outside the repo
- [ ] Before sending approved emails: `verify-approved` passes

## Data note

All data in this repo is synthetic. Before pointing this agent at real data, follow "Before using real data" in [SECURITY.md](SECURITY.md), and confirm who owns approval for each decision above.

## Review

Review this policy whenever the agent gains a new capability, connects to an external system, or is scheduled to run unattended.
