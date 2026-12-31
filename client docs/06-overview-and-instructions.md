# Overview and Instructions: Collections Agent

Dec 30, 2026 · Kamil Kolacek

*A guide for the AR team that runs the agent each week or month: what it does, what to prepare, how to run it, how to review and approve what it produces, and where it stops. Every example uses the synthetic sample data for the fictional Lumina Streaming Co.*

## What it is

The collections agent works the overdue receivables the way a careful collections analyst would. It ranks every past-due account by risk-weighted expected loss, flags customers whose payments are getting later, computes DSO and cash at risk, routes disputed invoices to their owners, and drafts a collection email for each account in the right tone. A person approves every email, and a person sends it.

- **Python does the math**: aging, days late and the payment trend, the 0-100 risk score, the tone tier, dispute routing, DSO, best possible DSO, average days delinquent, cash at risk, expected loss, draft validation and the audit log. Same answer every time, covered by 57 automated tests.
- **Claude Code does the judgment**: it explains the ranking, writes a short read on each deteriorating customer, drafts each email in its tier's tone, suggests next steps on disputes and writes the run report. It flags where it thinks the policy output looks wrong but cannot change it.
- **People decide**: named approvers release emails, the Controller decides on credit holds and write-offs, dispute owners resolve disputes.

## Who does what

| Role | Each run |
| --- | --- |
| AR or systems owner | Exports the four input files at the cut-off date |
| Preparer (AR analyst) | Runs the analysis and `/collections-run`, ties out the totals, reads the run report |
| Approver (AR specialist, AR manager or Controller, named in the policy file) | Reads each draft, approves or rejects it with their name, runs `verify-approved`, sends from their own mail client |
| Second approver (AR manager or Controller) | Releases final notices and any email that mentions a credit hold |
| Controller | Decides on hold recommendations; signs off any policy change |
| Dispute owners | Work the dispute queue; decide credits with the Controller |

## When to run it

Run it at each month-end once the AR aging is final, and weekly in between if the team works collections weekly. Each run is a separate folder, so runs never overwrite each other. On the sample, the cut-off is Oct 31, 2026.

## What to prepare

Four CSV files with these column names, exported from the ERP (for example NetSuite, SAP or Workday). One currency per run.

| File | Columns | What it holds |
| --- | --- | --- |
| `customer_master.csv` | customer id and name, segment, credit limit, payment terms in days, account owner and email, AP contact email, currency | One row per customer |
| `ar_aging.csv` | as-of date, customer id, invoice id, invoice and due dates, original and open amount, currency | Every open invoice at the cut-off |
| `payment_history.csv` | customer id, invoice id, invoice and due dates, invoice amount, paid date, paid amount | Invoices paid in the last 13 months |
| `disputes.csv` | dispute id, customer id, invoice id, opened date, reason, disputed amount, status, dispute owner | Every open dispute |

The run stops with a `DATA ERROR` that names the file and row if a customer is unknown, an id is duplicated, an amount is negative or not a number, currencies are mixed, a date is impossible or after the cut-off, an open amount exceeds the original, or a dispute points to an invoice that is not open. Fix the data; never work around the check.

## How to run it

You need Python 3.10 or later and Claude Code. There is nothing to install.

```
# 1. Get the code
git clone https://github.com/kamilkolacek/collections-agent.git
cd collections-agent

# 2. The math: writes output/runs/<run id>/
python3 -m collections_agent analyze                     # sample data
python3 -m collections_agent analyze --data path/to/folder   # your own four files

# 3. The judgment: drafts, validation and the run report
claude
> /collections-run

# 4. See what is waiting
python3 -m collections_agent status
```

Other slash commands run one part: `/prioritize`, `/watchlist`, `/draft-emails`, `/ar-metrics`, `/dispute-queue` and `/review-status`. `python3 -m collections_agent customer C-1003` prints one customer's detail.

## What it writes

Each run writes to `output/runs/<run id>/`. A complete example is in `examples/sample-run/`.

| File | Read it for |
| --- | --- |
| `run_report.md` | Start here: summary, metrics, ranked worklist with rationale, watchlist, disputes, hold recommendations, policy flags, controls status and the audit-log head hash |
| `worklist.csv` | The ranked accounts to chase, with tier, past due, oldest item, risk score, trend and hold flag |
| `dispute_queue.csv` | Every disputed invoice, its owner and reason; never dunned |
| `analysis.json` | Every figure behind the report, per customer and per invoice |
| `review_queue/<customer>.md` | One email draft per worklist account, status PENDING_APPROVAL |
| `audit_log.jsonl` | Hash-chained record of the run: input hashes, policy fingerprint, validations, approvals, rejections |

## How to review

Work in this order. On the sample, the run has 13 drafts for $1,502,155 and four disputed invoices.

1. **Tie out.** Check that total open AR in the run report ($2,939,942 on the sample) matches the AR control account in the general ledger at the cut-off.
2. **Read the run report.** Confirm the headline figures against `analysis.json` (the report is written by Claude, so tie the totals). Read the watchlist and the policy flags; on the sample, the report flags that Redwood Sports Bars reads as stable although it has stopped paying.
3. **Check validation.** `python3 -m collections_agent validate` must show every draft passing all 12 controls. A failing draft cannot be approved.
4. **Read every draft.** Check the recipient, the invoices, the amount and the tone. Tiers are set by the oldest undisputed past-due item:

| Tier | Oldest undisputed item | What the email does | Approvers |
| --- | --- | --- | --- |
| Friendly | 1-30 days | A brief nudge; asks for payment status or a date within 5 business days | One |
| Firm | 31-60 days | Asks for payment or a committed date within 5 business days; offers a call | One |
| Escalation | 61-90 days | Copies the account owner; asks for the customer's finance leader to join a call | One |
| Final | Over 90 days | Asks for payment or an agreed plan within 10 business days; mentions a possible credit hold only when policy recommends one | Two, one an AR manager or Controller |

5. **Approve or reject.** In your own terminal, with your name as it appears in the policy file:

```
python3 -m collections_agent approve C-1003 --by "Jordan Blake"
python3 -m collections_agent approve C-1005 --by "Jordan Blake"  # final: 1st
python3 -m collections_agent approve C-1005 --by "Avery Chen"    # final: 2nd
python3 -m collections_agent reject C-1010 --by "Avery Chen" \
    --reason "Customer called; paying Friday"
python3 -m collections_agent verify-approved
```

6. **Send.** Approved emails are copied to `approved/`. After `verify-approved` passes, send each from your own mail client. Never edit an approved email; if it needs a change, have it redrafted and approved again.
7. **Record the head hash.** Run `python3 -m collections_agent verify-log` and keep the head hash somewhere the agent cannot write, such as a ticket or the close checklist.

## Holds, disputes and write-offs

The agent recommends and stops. Outside the agent:

- **Credit holds:** the Controller decides on each recommendation. Policy recommends a hold when the oldest undisputed item is over 90 days past due, or when open AR is over the credit limit with an item 61 days or more past due. On the sample: Horizon Sports Network, Polaris Fitness Studios and Orchid Wellness Apps.
- **Disputes:** the dispute owner works each item in `dispute_queue.csv`. A disputed invoice is held out of every email in full, even when only part of it is disputed (Summit Airlines: $18,000 disputed on a $114,411 invoice).
- **Write-offs:** the Controller or CFO, never the agent.

## Setting it up for your company

1. Export the four files and run `analyze --data` on a closed month.
2. Review `collections_agent/config.py` with the Controller: tier boundaries, the 10-day deterioration threshold, risk weights and bands, hold rules, reserve rates and the approver list with roles. Record the policy fingerprint each run shows.
3. Replace the sample company's mailbox, signature and tone guide in `templates/` with your own, and have counsel read the tone guide.
4. Keep the repository private and the output folder access-controlled; it holds customer contacts and balances.
5. Compare the first runs with what your collections team did that month before any email goes out.

## Limits

- It never sends email, places a hold, writes off a balance or writes to the ERP.
- Approvers are identified by a typed name checked against a list, not a login.
- It does not tie open AR to the general ledger; the preparer does.
- Expected loss uses fixed reserve rates by aging bucket, not your loss history.
- The trend check can miss a customer who stops paying if one payment falls inside the 90-day window.
- It handles one currency per run. It gives no legal advice on collection practice.
