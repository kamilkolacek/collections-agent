# collections-agent

[![tests](https://github.com/kamilkolacek/collections-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/kamilkolacek/collections-agent/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

**An open-source Claude Code agent that runs AR collections the way a good collections analyst would. It ranks overdue accounts by risk, flags customers whose payment behavior is getting worse, calculates DSO and cash-at-risk, and drafts tone-appropriate collection emails that a person approves before anything goes out.**

Part of an order-to-cash (O2C) agent series. All data is synthetic, for the fictional **Lumina Streaming Co.**

> Python does the math. Claude does the judgment. A person approves every email. Nothing is sent automatically.

![How the collections agent works](docs/process.png)

## Watch it run

[**Collections Agent Step-by-Step Video**](media/Collections%20Agent%20Step-by-Step%20Video.mp4) (narrated, 2 min 12 s): the agent loads the sample data, ages the receivables, finds the customers paying later, ranks the worklist, routes disputes, drafts and checks 13 emails, and hands them to the approvers. The screens are mock-ups of the repo's own sample data, every figure comes from a run of the code, and nothing is sent. The voice is Kokoro (Apache 2.0).

## Client docs

[`client docs/`](client%20docs/) holds consulting materials built from the sample run at Oct 31, 2026, each as a PDF: an executive memo to the CFO, a controls and risk memo, a board presentation, a two-page collections dashboard, a client pitch deck with a 4-week pilot, and an overview and instructions guide. The decks are also editable PowerPoint, and every figure ties to the run's own output.

---

## What it does

| | |
|---|---|
| **Prioritizes the worklist** | Ranks every past-due account by risk-weighted expected loss, not just by balance size. A $300K invoice that is one day late doesn't outrank a 108-day-old balance. |
| **Flags deteriorating payers** | Compares how late a customer paid in the last 90 days with the 9 months before. It catches a customer slipping from 15 to 45 days late, and customers who have stopped paying. |
| **Drafts emails in four tone tiers** | Friendly reminder (1–30 days) → firm follow-up (31–60) → escalation to the account owner and finance leader (61–90) → final notice with a credit-hold recommendation (90+). |
| **Routes disputes correctly** | Disputed invoices go to the dispute owner, never into a dunning email. |
| **Calculates AR metrics** | DSO, Best Possible DSO, Average Days Delinquent, a 6-month DSO trend, cash-at-risk, and expected loss. |
| **Writes the run report** | Executive summary, rationale for each account, watchlist narratives, dispute next steps, and hold recommendations for the controller. |

See a full example in [`examples/sample-run/`](examples/sample-run/): the [run report](examples/sample-run/run_report.md) and [13 email drafts](examples/sample-run/review_queue/).

---

## 5-minute quickstart

**You need:** Python 3.10+ and [Claude Code](https://docs.claude.com/en/docs/claude-code/overview). No packages to install (standard library only).

```bash
# 1. Get the code (1 min)
git clone https://github.com/kamilkolacek/collections-agent.git
cd collections-agent

# 2. Run the deterministic analysis (10 sec)
python3 -m collections_agent analyze
```

You'll see something like:

```
Run 2026-10-31_122013  (as of 2026-10-31)
  Total AR $2,939,942 | past due $1,655,927 (56%) | DSO 74.4 (best possible 32.5, ADD 41.9)
  Cash at risk $693,842 | expected loss $175,362
  Worklist 13 | disputes 2 dispute-only | deteriorating 5 | hold recommended 3

  Rank  Customer                     Tier         Past due     Risk   Trend
     1  Horizon Sports Network       final          $499,709   63.2  DETERIORATING
     2  Northwind Media Partners     firm           $371,387   30.9  DETERIORATING
     3  Polaris Fitness Studios      final           $37,661   65.3  DETERIORATING
   ...
```

```bash
# 3. Let Claude do the judgment work (3 min)
claude
> /collections-run
```

Claude reads the analysis, drafts an email for every worklist account, checks each draft against 12 controls, and writes a run report. Then it stops and waits for you.

```bash
# 4. Check the evals pass
python3 -m unittest discover tests -v
```

---

## Approve and send

Approval is a human step, run in your own terminal. Claude is blocked from it.

```bash
python3 -m collections_agent status                                  # what's waiting
python3 -m collections_agent approve C-1003 --by "Jordan Blake"      # one approver is enough
python3 -m collections_agent approve C-1005 --by "Jordan Blake"      # final notice: first approval...
python3 -m collections_agent approve C-1005 --by "Avery Chen"        # ...second, senior approver releases it
python3 -m collections_agent verify-approved                         # prove nothing changed since approval
```

- **Who can approve:** the people in `APPROVERS` in [`collections_agent/config.py`](collections_agent/config.py). The demo approvers are Jordan Blake (AR specialist), Avery Chen (AR manager) and Sam Rivera (controller). Add yourself there; that's a policy change and shows up in the logged `policy_hash`.
- **Two-person rule:** final notices and any email that mentions a credit hold need two different approvers, at least one an AR manager or controller.
- **Sending:** approved emails are copied to `output/runs/<run_id>/approved/`. Run `verify-approved`, then send them from your own mail client.

---

## How it works

### Who does what

```mermaid
flowchart LR
    subgraph PY["Python: the math"]
        A["AR data<br/>4 CSV files"] --> B["Analyze<br/>aging · trends · risk · DSO"]
    end
    subgraph CL["Claude: the judgment"]
        C["Prioritize and explain"] --> D["Draft emails<br/>in 4 tone tiers"]
    end
    subgraph HU["People: the decisions"]
        F["Approve<br/>1 or 2 approvers"] --> G["Send from their<br/>own mail client"]
        H["Dispute owner"]
    end
    B --> C
    D --> E{"12 automated<br/>checks"}
    E -- fail --> D
    E -- pass --> F
    B -. disputed invoices .-> H

    classDef py fill:#EEEDFE,stroke:#534AB7,color:#26215C
    classDef cl fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    classDef hu fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
    class A,B,E py
    class C,D cl
    class F,G,H hu
    style PY fill:#FFFFFF,stroke:#534AB7
    style CL fill:#FFFFFF,stroke:#0F6E56
    style HU fill:#FFFFFF,stroke:#993C1D
```

### The gates every email passes

```mermaid
flowchart TD
    D["Claude writes a draft<br/>status: PENDING_APPROVAL"] --> V{"12 automated<br/>checks"}
    V -- "any check fails" --> X["Back to Claude to fix"]
    X --> D
    V -- "all pass" --> T{"Final notice or<br/>credit hold?"}
    T -- no --> A1["1 approver signs"]
    T -- yes --> A2["2 different approvers<br/>one AR manager or controller"]
    A1 --> L[("Audit log records<br/>the email's fingerprint")]
    A2 --> L
    L --> R["Copied to approved/"]
    R --> P{"verify-approved:<br/>unchanged since approval?"}
    P -- yes --> S["A person sends it"]
    P -- no --> B["Stopped: email was<br/>edited after approval"]

    classDef gate fill:#EEEDFE,stroke:#534AB7,color:#26215C
    classDef human fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
    classDef stop fill:#FCEBEB,stroke:#A32D2D,color:#501313
    class V,T,P,L gate
    class A1,A2,S human
    class B,X stop
```

### What the agent can and can't touch

```mermaid
flowchart LR
    subgraph ONLY["Only people"]
        direction TB
        p1["Approve and send"]
        p2["Place credit holds"]
        p3["Change config.py<br/>(logged as policy_hash)"]
    end
    subgraph CANT["Claude is blocked from"]
        direction TB
        n1["Approving or rejecting"]
        n2["Sending email or<br/>posting to the web"]
        n3["Editing data/, approved/<br/>or audit logs"]
        n4["Changing policy or<br/>its own guardrails"]
    end
    subgraph CAN["Claude can"]
        direction TB
        c1["Read the data and analysis"]
        c2["Write drafts<br/>(PENDING_APPROVAL only)"]
        c3["Write the run report"]
    end

    classDef can fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    classDef cant fill:#FCEBEB,stroke:#A32D2D,color:#501313
    classDef only fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
    class c1,c2,c3 can
    class n1,n2,n3,n4 cant
    class p1,p2,p3 only
    style CAN fill:#FFFFFF,stroke:#0F6E56
    style CANT fill:#FFFFFF,stroke:#A32D2D
    style ONLY fill:#FFFFFF,stroke:#993C1D
```

The "blocked" column is enforced in code, not just in the agent's instructions: deny rules in [`.claude/settings.json`](.claude/settings.json), a guard hook ([`.claude/hooks/guard.py`](.claude/hooks/guard.py)) that inspects every command Claude runs, and an approval check that trusts only the audit log.

| Python: deterministic, unit-tested | Claude: judgment |
|---|---|
| Aging buckets and days past due | Risk narrative for each customer |
| Days-late trend and deterioration flag | Prioritization rationale and next steps |
| Risk score 0–100 with component breakdown | Email drafting in the right tone |
| Tone tier (from the oldest undisputed past-due item) | Escalation and credit-hold recommendations |
| Dispute routing | Dispute-handling recommendations |
| DSO, BPDSO, ADD, cash-at-risk, expected loss | Run report and executive summary |
| Draft validation, approval, audit log | Flagging where policy output looks wrong |

Every policy setting (tier boundaries, trend threshold, risk weights, hold rules, reserve rates, approvers, banned phrases) lives in one file, [`collections_agent/config.py`](collections_agent/config.py), so a controller can review the policy without reading code.

---

## Controls

Collections emails go to customers, so they get the same control discipline as a journal entry.

**1. Twelve checks on every draft.** A draft can't be approved until it passes all of them:

| # | Control |
|---|---|
| C1 | Only customers with undisputed past-due items get a dunning email |
| C2 | Tone tier matches the computed tier |
| C3 | Only undisputed past-due invoices are requested |
| C4 | No disputed invoice number appears anywhere in the draft |
| C5 | Amount requested ties to the listed invoices and appears in the body |
| C6 | Every listed invoice is named in the body |
| C7 | Correct recipient; account owner cc'd on escalation and final notices; no other cc |
| C8 | Credit-hold language appears only when policy recommends a hold, and must appear when it does |
| C9 | No threats, fees or pressure (legal action, collection agency, late fees, interest, "final warning") |
| C10 | Status is backed by the audit log: no hand-edited approvals, no self-approval |
| C11 | **Fraud guard:** no bank, wire or remittance details, links, phone numbers or unknown email addresses |
| C12 | Every dollar figure in the email ties to the total or a listed invoice |

**2. Approvals you can prove.** Each approval is logged with a SHA-256 fingerprint of the email. An email counts as approved only if the audit log holds enough approvals for that exact fingerprint. Hand-editing `status: APPROVED` fails, and so does changing an email after it was approved (`verify-approved` catches both).

**3. Two-person rule** for final notices and credit-hold emails, from a named approver list.

**4. No auto-send.** There is no send code anywhere in the repo, and an eval checks for that.

**5. Agent guardrails in code.** The guard hook blocks approving (by any route), sending, and writing to `data/`, `approved/`, audit logs, `config.py` and `.claude/`.

**6. Audit log for each run.** Hash-chained and append-only, recording input-file hashes, the policy fingerprint, validations, approvals and rejections. `verify-log` checks the chain and prints the head hash for the run report.

**7. Fail loudly on bad data.** Unknown customers, duplicates, negative or non-numeric amounts, mixed currencies, impossible dates and orphan disputes all stop the run.

**8. Spreadsheet-safe output.** CSV cells that could run as Excel formulas are escaped.

The threat model and known limitations are in [SECURITY.md](SECURITY.md). Decision ownership is in [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md).

---

## Evals

[`EVALS.md`](EVALS.md) lists 35 named test cases with expected results, such as *"a customer trending from 15 to 45 days late must be flagged"*, *"a disputed invoice must route to dispute handling, not dunning"* and *"the agent can't approve its own drafts, however it words the command"*. The 57 automated tests in [`tests/test_evals.py`](tests/test_evals.py) cover the named cases plus extra edge cases. They run on every push via GitHub Actions on Python 3.10 to 3.13. Judgment cases (tone, rationale) have a review rubric.

---

## Metric definitions

| Metric | Definition |
|---|---|
| **DSO** | Total open AR ÷ credit sales in the last 90 days × 90 |
| **Best Possible DSO** | Current (not yet due) AR ÷ last-90-day sales × 90 |
| **Average Days Delinquent (ADD)** | DSO − Best Possible DSO: the part collections can fix |
| **Cash at risk** | Past-due AR on High-risk accounts + all disputed balances |
| **Expected loss** | Σ open balance × reserve rate by bucket (2% / 10% / 25% / 50% for 1–30 / 31–60 / 61–90 / 90+) |
| **Priority value** | Expected loss on undisputed past-due items × (1 + risk score / 100) |
| **Deteriorating** | Average days late on payments in the last 90 days is ≥ 10 days worse than the prior 9 months, or no payments in 90 days while past due |
| **Risk score** | Aging severity (30) + oldest past-due (20) + trend (20) + credit utilization (15) + chronic lateness (10) + open dispute (5). High ≥ 45, Medium ≥ 25 |

---

## Commands

| Command | What it does |
|---|---|
| `/collections-run` | Full run: analyze → drafts → validate → run report |
| `/prioritize` | Ranked worklist with a rationale for each account |
| `/watchlist` | Deteriorating customers with risk narratives |
| `/draft-emails [IDs]` | Draft or redraft emails into the review queue |
| `/ar-metrics` | DSO, BPDSO, ADD, cash-at-risk, DSO trend |
| `/dispute-queue` | Dispute-handling recommendations |
| `/review-status` | Queue status, validation, approval evidence, audit-log check |

CLI: `python3 -m collections_agent {analyze | customer | validate | status | approve | reject | verify-log | verify-approved}`. Or `pip install .` and use `collections-agent <command>`.

---

## The demo data

Twenty fictional Lumina Streaming Co. B2B customers (ad agencies, hotel chains, airlines, cable operators, gyms), with 13 months of invoices and payments, as of **October 31, 2026**. Each eval scenario is built into the data: a customer sliding from 15 to 45 days late, a chronically late but stable payer, an enterprise account that stopped paying after a partial payment, a customer with one disputed and one undisputed invoice, and more.

```
data/customer_master.csv    segment, credit limit, terms, account owner, AP contact
data/ar_aging.csv           open invoices as of 2026-10-31
data/payment_history.csv    paid invoices, Oct 2025 – Oct 2026
data/disputes.csv           open disputes
```

Regenerate with `python3 scripts/generate_data.py` (deterministic, fixed seed; CI checks it reproduces exactly).

**To use your own data**, export the same four files from your ERP (NetSuite, SAP, Workday, and so on) with the column names above, then run `python3 -m collections_agent analyze --data path/to/folder`. Read [SECURITY.md](SECURITY.md#before-using-real-data) first.

---

## Repo layout

```
CLAUDE.md                    agent instructions and hard rules
INSTRUCTIONS.md              short setup and troubleshooting
HUMAN_IN_THE_LOOP.md         who decides what
SECURITY.md                  threat model, limitations, reporting
EVALS.md                     eval cases and expected results
.claude/commands/            slash commands
.claude/settings.json        permission rules + guard hook registration
.claude/hooks/guard.py       blocks approvals, sending and protected-file writes
collections_agent/           deterministic engine (config, calc, engine, review_queue, audit, cli)
templates/                   email tone guide, run report template
data/                        synthetic inputs
docs/process.png             the one-page process diagram
examples/sample-run/         a complete example run (analysis, drafts, report, audit log)
media/                       narrated step-by-step video of a run
client docs/                 memos, board deck, dashboard, pitch deck and guide for clients
tests/test_evals.py          automated evals
.github/workflows/tests.yml  CI: evals on Python 3.10–3.13
```

---

## Disclaimer

Demo project with synthetic data. It's not legal or accounting advice. Collections communications may be subject to laws and contract terms in your jurisdiction, so review your policy with your controller and counsel before using anything like this with real customers.

MIT License · Built by [Kamil Kolacek](https://www.linkedin.com/in/kamil-kolacek) with Claude Code.
