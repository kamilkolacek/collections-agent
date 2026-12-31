# Controls and Risk Memo: Collections Agent

Dec 30, 2026 · Kamil Kolacek

**To:** [Client Name] Controller, AR Manager and Internal Audit
**From:** Kamil Kolacek
**Re:** Control design of the collections agent ahead of a pilot

*This memo assesses control design only, on synthetic sample data for the fictional Lumina Streaming Co. It is not an audit opinion, and it is not legal, credit or accounting advice. Collections messages can be subject to consumer and commercial collection law and to customer contracts, which counsel should review.*

The collections agent ranks overdue accounts, flags customers who are paying later, computes DSO, cash at risk and expected loss, and drafts collection emails in four tone tiers for people to approve. It reads four files exported from the ledger and writes files; it has no connection to the ERP, the mail server or any customer. The control design is strong for a tool whose output reaches customers: the arithmetic is deterministic and tested, every draft must pass 12 automated checks before anyone can approve it, approvals are proven by a hash-chained audit log rather than by a status field, final notices need two people, and the agent is blocked in code from approving, sending or changing its data and policy. The main weaknesses are that an approver is identified by a typed name rather than a login, that receivables are not tied to the general ledger before a run, and that the expected-loss rates are fixed percentages rather than a reserve method grounded in loss history. All three should be addressed before real customer data is used.

## Where the agent sits in the collections cycle

| Step | Who | What happens | Output |
| --- | --- | --- | --- |
| 1. Export | AR or systems owner | Customer master, open invoices at the month-end, 13 months of paid invoices and open disputes exported as four CSV files | `data/`, restricted |
| 2. Analyze | Python, deterministic | Load checks, aging, payment trend, risk score, tier, dispute routing, DSO, cash at risk, expected loss, ranked worklist | `analysis.json`, `worklist.csv`, `dispute_queue.csv`, audit log entry |
| 3. Draft | Claude Code | One email per worklist customer in its tier's tone, and a run report with rationale, watchlist, dispute steps and hold recommendations | `review_queue/*.md`, `run_report.md` |
| 4. Validate | Python | Each draft checked against 12 controls; failures go back to Claude to fix | Validation logged |
| 5. Approve | Named approvers, in their own terminal | One approver per draft; two different approvers for final notices and any credit-hold mention, one an AR manager or controller | Approval logged with the email's SHA-256 fingerprint; copy in `approved/` |
| 6. Send | The approver | `verify-approved` proves nothing changed since approval; a person sends from their own mail client | Outside the agent |
| 7. Holds, disputes, write-offs | Controller, dispute owners, CFO | Decide on the recommendations in their own systems | Outside the agent |

On the sample run at Oct 31, 2026, step 3 produced 13 drafts for $1,502,155, step 4 passed all 13, and the run stopped at step 5 with every draft waiting for approval.

## Control matrix

| Objective | Risk | Control in the agent | Control the client adds | Evidence |
| --- | --- | --- | --- | --- |
| Inputs are complete and valid | Bad data gives confident wrong numbers | Load stops on unknown customers, duplicates, negative or non-numeric amounts, mixed currencies, impossible or future dates, open above original and orphan disputes; input file hashes logged | Tie total open AR to the GL control account before each run (gap 2) | Run log; signed tie-out |
| Numbers are right | Arithmetic or definition error | All math in tested Python; 57 automated tests, run on four Python versions on every push | Re-perform DSO and aging on the first live month | Test results; workpaper |
| Policy is applied consistently | Thresholds drift or are changed quietly | Tiers, trend thresholds, risk weights, hold rules, reserve rates and approvers in one file; its SHA-256 logged on every run; the agent is denied edits to it | Controller signs off the file and records the fingerprint | `policy_hash` in each run |
| Disputed invoices are not dunned | A customer is chased for an amount in dispute | Routing removes disputed invoices; C1, C3 and C4 fail any draft that requests or names one | Dispute owners work the dispute queue | Dispute queue; validation log |
| Emails are accurate | Wrong amount or invoice reaches a customer | C5 total ties to the listed invoices; C6 every invoice named; C12 every dollar figure ties | Approver reads each draft | Validation and approval log |
| Emails are appropriate | Threats, fees or pressure; wrong tone for the age | C2 tier matches the computed tier; C8 hold language only when policy recommends it; C9 blocks legal threats, agencies, fees, interest and "final warning" | Counsel reviews the tone guide | Tone guide sign-off |
| No payment-redirection fraud | A draft carries new bank or remittance instructions | C11 blocks bank, wire, ACH and remit-to wording, links, phone numbers and unknown addresses | Treasury confirms remittance details are never sent by AR email | Validation log |
| Only approved emails go out | An unapproved or altered email is sent | Approval counts only if the audit log holds it for the email's exact fingerprint (C10); `verify-approved` re-checks before sending; no send code exists | Approver runs `verify-approved` before sending | Audit log; verify output |
| Severe actions need two people | One person releases a final notice or hold threat | Two different approvers, at least one AR manager or controller | Approver list kept to named, current staff | Audit log |
| The record cannot be altered | The log is edited after the fact | Hash-chained, append-only log; `verify-log` prints the head hash | Store the head hash outside the repository each run (gap 3) | Head hash in a ticket or close checklist |

## Segregation of duties

- **The agent drafts and people decide.** The agent cannot approve, reject, send, place a hold or write off a balance, and the drafter's own name is refused as an approver.
- **Approval is separate from preparation.** The analyst who runs the agent should not approve the drafts. Of the three sample approvers, Jordan Blake is an AR specialist, Avery Chen an AR manager and Sam Rivera the Controller.
- **Final notices need two different people,** one of them an AR manager or the Controller. The same person cannot approve twice.
- **Holds, credits and write-offs stay with their owners.** Holds with the Controller, dispute credits with the dispute owner and the Controller, write-offs with the Controller or CFO.
- **Policy changes need the Controller.** A new approver or a softer threshold changes the policy fingerprint in every later run.

## Data handling

| Data | Contents | Who may see it |
| --- | --- | --- |
| Input files | Customer names, AP contacts, credit limits, terms, open invoices, payment history, dispute reasons | AR, the Controller and the systems owner |
| Run outputs | Worklist, risk scores, trends, hold recommendations, dispute queue | AR, the Controller, account owners for their own customers |
| Email drafts and approved copies | Customer contact, invoice numbers and amounts | AR approvers; the account owner when copied |
| Audit log | Input hashes, policy fingerprint, validations, approvals with names and email fingerprints | AR manager, Controller, internal audit |

- **Exports, not a live connection.** The agent reads files. It needs no ERP credentials and writes nothing back.
- **Real data stays out of the repository.** The output folder is excluded from version control; inputs should live in a private copy with access limited to AR and the Controller.
- **Model data use.** When Claude drafts the emails and the run report, customer names, contacts, balances, invoice numbers and dispute reasons are sent to the Claude model. The client's legal and IT teams should confirm data processing terms and residency first.
- **Spreadsheet safety.** CSV cells that could run as Excel formulas are escaped.

## AI-specific risks

| Risk | Where it shows up | Mitigation |
| --- | --- | --- |
| Wrong figure in an email | Claude writes the body text | Every dollar figure must tie to the total or a listed invoice (C12), or the draft cannot be approved |
| Wrong figure in the run report | Claude writes the report from `analysis.json` | Instruction only: the report is not machine-checked (gap 5). The reviewer ties its headline figures to `analysis.json` |
| Prompt injection | Customer names and dispute reasons are free text | Data is treated as data; every hard rule is also enforced in code, so a manipulated agent still cannot approve, send or write protected files |
| Self-approval | The agent tries to release its own drafts | Settings deny rule, a guard hook that blocks approval however the command is worded, an approver allowlist, and approval evidence that only the audit log provides |
| Pattern gaps | C9 and C11 use word lists | They catch common wording, not every phrasing; the approver reads every email |
| Overconfident narrative | A hypothesis in the run report reads as fact | The report labels its reads as hypotheses and its re-rankings as advisory; the deterministic rank stands |

## Gaps and remediation

These come from reading the repository, re-running its tests and its analysis on the sample data, and checking the sample run's drafts and report against `analysis.json`.

| # | Gap | Severity | Remediation before a pilot |
| --- | --- | --- | --- |
| 1 | Approver identity is a typed name checked against a list, not an authenticated login | High | Take the approver from single sign-on or the operating-system user |
| 2 | Total open AR ties to the aging file, but nothing ties it to the general ledger's AR control account | High | Add a tie-out to the GL balance that stops the run when it fails |
| 3 | Someone with write access could regenerate the whole audit log; the hash chain catches edits, not a rebuild | Medium | Record the head hash outside the repository every run; write the log to append-only storage in production |
| 4 | Expected loss uses fixed rates by bucket (2%, 10%, 25%, 50%, and 0% for current) and includes disputed balances; it is not a reserve estimate based on the client's loss history | Medium | Calibrate rates to history with the Controller, or label the figure as a collections priority measure only |
| 5 | The run report is written by Claude and not checked by code | Medium | Extend the figure check to the report, or generate its tables in Python |
| 6 | The trend check misses a customer who stops paying if one payment falls inside the 90-day window: Redwood Sports Bars has three unpaid invoices and no payment since Aug 5 but reads as stable | Medium | Add a "days since last payment" or "consecutive unpaid invoices" signal (already logged as a known gap in the evals) |
| 7 | The guard hook works only inside Claude Code; it does not stop a person or another tool with shell access | Medium | File permissions on data, policy, logs and approved copies; code review for policy changes |
| 8 | A partially disputed invoice is held out of dunning in full: Summit's $18,000 dispute holds a $114,411 invoice, and cash at risk counts the full $153,772 of disputed invoices against $37,227 actually disputed | Low | Decide the policy: keep whole-invoice holds, or let the dispute owner request the undisputed part |
| 9 | Payment history holds only invoices paid in full; a partial payment shows only as a lower open amount with no date (Horizon's $60,000 on its June invoice) | Low | Export payment-level data so partial payments count in the trend |
| 10 | The sample data plants each eval scenario, and the sample drafts were written knowing the controls, so the sample results are not a blind test | Medium | Test on a closed month of the client's own data and compare with what the collections team did |

## Recommendation

Proceed to a four-week pilot on the client's own exported data, on the condition that gaps 1 and 2 are closed first and the policy file is signed off by the Controller with its fingerprint recorded. Gaps 3 to 7 should be closed before the agent runs every week without close supervision. The pilot passes only if total open AR ties to the GL to the dollar every run, no draft that reaches an approver names a disputed invoice, at least [80]% of drafts are approved without a material edit, and the AR team agrees with at least [80]% of the deteriorating flags.
