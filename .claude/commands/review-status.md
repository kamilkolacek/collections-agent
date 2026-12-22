---
description: Review-queue status, draft validation results and audit-log integrity
---

Run these and summarize the results in a short table:

1. `python3 -m collections_agent status`: each draft's tier, status and approver
2. `python3 -m collections_agent validate`: control pass/fail per draft
3. `python3 -m collections_agent verify-approved`: every approved email matches an approval in the log
4. `python3 -m collections_agent verify-log`: audit-log hash-chain check and head hash

Then list what is waiting on a human: drafts pending approval, drafts waiting for a second
approver (`PENDING_SECOND_APPROVAL`), holds needing a controller decision, disputes needing an owner.
If `verify-approved` or `verify-log` fails, lead with that: it means a file was changed outside the
approval workflow. You cannot approve, reject or send anything. Say so if asked.
