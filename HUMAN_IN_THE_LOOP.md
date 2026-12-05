# Human-in-the-Loop Policy: Collections Agent

## Purpose

This document says where a person must review or approve work in Collections Agent, and what the agent must never do on its own.

## Scope

The analysis engine (`collections_agent`) and the Claude Code workflow that drafts collection emails and the run report.

## Decision authority

| Decision | Agent alone? | Human required |
|---|---|---|
| Rank accounts and compute AR metrics | Yes | None |
| Draft collection emails | Yes, as drafts | Collector approves every email |
| Send any email | No | Collector or AR manager |
| Route a disputed invoice | Yes, to the dispute owner only | Dispute owner |
| Place a credit hold | Recommendation only | Controller |
| Write off a balance | No | Controller / CFO |

## What the agent must never do autonomously

1. Send an email automatically.
2. Put a disputed invoice into a dunning email.
3. Place a credit hold or write off a balance.
4. Change risk weights or tone tiers without review.

## Human review checkpoints

- [ ] Before any email draft is sent
- [ ] Before any hold recommendation is acted on
- [ ] After any change to risk or tier rules

## Data note

All data in this repo is synthetic. Before pointing this agent at real data, review `SECURITY.md` or `PRIVACY.md` where present, and confirm who owns approval for each decision above.

## Review

Review this policy whenever the agent gains a new capability, connects to an external system, or is scheduled to run unattended.
