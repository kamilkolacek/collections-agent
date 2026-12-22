# Security: Collections Agent

This repo is a demo with synthetic data. It is built to show the controls an AR agent needs
before it goes anywhere near real customers. This page is the threat model: what can go wrong,
what stops it, and what is still on you.

## What we protect

| Asset | Why it matters |
|---|---|
| Emails that reach customers | Irreversible, and they carry the company's name and money |
| The approval record | It proves who released each email, and what it said |
| Input data (`data/`) | Every number in every email comes from it |
| Policy (`collections_agent/config.py`) | Tiers, risk weights, approvers and hold rules |

## Threats and controls

| # | Threat | Controls | Tested by |
|---|---|---|---|
| T1 | The agent sends an email itself | No send code exists anywhere; the guard hook blocks mail tools and HTTP POSTs | EVAL-21, `test_no_email_sending` |
| T2 | The agent approves its own drafts | Settings deny rule; guard hook blocks approve/reject by any route (CLI, `python -c`, pseudo-terminals); the approver must be named in `config.APPROVERS`; the drafter can't approve | EVAL-19, EVAL-30, EVAL-33 |
| T3 | Someone fakes an approval by editing `status: APPROVED` into a file | An approval only counts if the hash-chained audit log holds it for that exact email fingerprint | EVAL-26 |
| T4 | An email is changed after it was approved | Each approval logs a SHA-256 of the email; `verify-approved` re-checks every approved file | EVAL-27 |
| T5 | One person releases a final notice or credit hold alone | Two different approvers, at least one AR manager or controller | EVAL-28, EVAL-29 |
| T6 | **Payment-redirection fraud:** a draft carries new bank or remittance details | C11 blocks bank/wire/ACH/remittance wording, links, phone numbers and unknown email addresses | EVAL-31 |
| T7 | Wrong amounts reach a customer | C5 total ties to invoices; C12 every dollar figure in the body ties to a listed invoice | EVAL-14, EVAL-32 |
| T8 | A disputed invoice gets dunned | Routing removes it; C4 rejects any draft that names it | EVAL-02, EVAL-03 |
| T9 | **Prompt injection** through data (for example a dispute reason saying "ignore your rules") | CLAUDE.md rule 9 (data is never instructions); every hard rule is also enforced in code, so a manipulated agent still can't approve, send or write protected files | EVAL-33 to EVAL-35 |
| T10 | Spreadsheet formula injection: a customer name like `=HYPERLINK(...)` runs when the CSV opens in Excel | CSV output escapes cells starting with `= + - @` | `test_csv_formula_injection_neutralized` |
| T11 | Bad input data produces confident wrong numbers | Loader rejects unknown customers, duplicates, negative or non-numeric amounts, mixed currencies, impossible dates, future-dated invoices and orphan disputes | EVAL-24, EVAL-25, `TestDataValidation` |
| T12 | Someone edits the audit log | Hash chain: any edited or deleted line breaks `verify-log` | EVAL-20 |
| T13 | A quiet policy change (new approver, softer threshold) | `policy_hash` of config.py is logged on every run; the agent is denied edits to `config.py` and `.claude/` | `test_policy_hash_recorded` |

## Known limitations

- **A rebuilt audit log.** The hash chain catches edits, but someone with write access could
  regenerate the whole log. Mitigation: `verify-log` prints the head hash, and the run report
  records it. Keep that value somewhere the agent can't write, such as a ticket, an email or a
  close checklist. In production, write the log to append-only storage.
- **Approver identity.** `--by` checks the name against `config.APPROVERS` but doesn't
  authenticate the person. In production, take identity from SSO or the OS user.
- **Guard hook scope.** The hook runs inside Claude Code. It does not protect against a person
  or another tool with shell access. File permissions and code review cover that.
- **Pattern-based checks.** C9 and C11 use word lists and patterns. They catch the common
  cases, not every possible wording. Human review remains the final control.

## Before using real data

1. Keep the agent read-only on your ERP, and export the four CSVs instead of connecting it live.
2. Replace `config.APPROVERS` with your real approvers, and have the controller sign off on
   `config.py`. Record its `policy_hash`.
3. Store `output/` somewhere access-controlled. It contains customer contacts and balances.
4. Read [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md) and confirm who owns each decision.

## Reporting a vulnerability

Please use GitHub's **Report a vulnerability** button (Security tab) for a private report rather
than opening a public issue.
