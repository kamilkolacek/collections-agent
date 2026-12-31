# Client docs

Six pieces for taking the collections agent to a client, a CFO or a board. Each comes as a PDF to send; the memos and the guide also have a Markdown copy that reads on GitHub, and the two decks come as editable PowerPoint in Arial.

| # | Document | For | Files |
|---|---|---|---|
| 1 | Executive memo | A CFO: receivables and DSO at Oct 31, 2026, who to call first, customers paying later, disputes, credit holds and the decisions needed | [Markdown](01-executive-memo.md) · [PDF](01-executive-memo.pdf) |
| 2 | Controls and risk memo | The Controller, the AR manager or internal audit: where the agent sits, control matrix, segregation of duties, data handling, AI risks, gaps to close before a pilot | [Markdown](02-controls-and-risk-memo.md) · [PDF](02-controls-and-risk-memo.pdf) |
| 3 | Board presentation, 9 slides | An audit committee: summary, DSO trend, aging and expected loss, the worklist, deteriorating customers, disputes and holds, decisions | [PowerPoint](03-board-presentation.pptx) · [PDF](03-board-presentation.pdf) |
| 4 | Collections dashboard, 2 pages | A one-glance view: headline figures, DSO by month, aging and expected loss, the ranked worklist, the watchlist, disputes, credit holds and the review queue | [PDF](04-collections-dashboard.pdf) |
| 5 | Client pitch deck, 11 slides | A first meeting with a prospective client: problem, what the agent finds, risk-weighted ranking, early warning, how it works, controls, a 4-week pilot and pass marks | [PowerPoint](05-client-pitch-deck.pptx) · [PDF](05-client-pitch-deck.pdf) |
| 6 | Overview and instructions | The AR team that runs it: inputs, commands, outputs, how to review and approve, holds and disputes, set-up and limits | [Markdown](06-overview-and-instructions.md) · [PDF](06-overview-and-instructions.pdf) |

Documents 1, 3 and 4 are written as if for the fictional Lumina Streaming Co., as of the Oct 31, 2026 run, before any email is approved or sent. Every figure comes from the agent's own output for the sample data in [`examples/sample-run/`](../examples/sample-run/): `analysis.json` and the 13 drafts in `review_queue/`. A fresh `python3 -m collections_agent analyze` on Dec 30, 2026 gave identical figures (only the run id and timestamp differ), all 57 tests passed, and the 13 sample drafts passed all 12 controls. The repository's own [run report](../examples/sample-run/run_report.md), [process diagram](../docs/process.png) and [narrated video](../media/) are unchanged and go well with these documents.

Points worked around, none of which changes a figure:

- The main README and `EVALS.md` describe Northwind Media Partners as sliding from about 15 to about 45 days late. The run's averages are 23 days late in the nine months before and 38 in the last 90 days (individual payments go from 13 to 40). These documents use the run's figures.
- Cash at risk counts the full open amount of disputed invoices, $153,772, as the code and the metric definition intend. The amount actually in dispute is $37,227 (Summit Airlines' $18,000 claim holds a $114,411 invoice). The documents say so wherever cash at risk appears.
- The run report describes Cedar Valley Cable as about 55 days late in one place and about 57 in another. The run gives 57 for the last 90 days and 55 for the nine months before; these documents use 57.
- Horizon Sports Network's $60,000 partial payment shows only as a lower open amount on its June invoice; the data has no date for it. The documents state the amount and the policy's "no payment in 90 days" signal, not a date.

Targets and names in [brackets] in the controls memo, the board deck's decision dates and the pitch deck are placeholders to fill in per client.

Nothing here is legal, credit or accounting advice. The company, its customers, account owners and approvers are made up, and no firm has reviewed or endorsed these documents.
