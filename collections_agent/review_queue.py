"""Human-in-the-loop review queue.

Claude writes drafts to  output/runs/<run_id>/review_queue/<customer_id>.md
with status PENDING_APPROVAL. This module:
  * validates every draft against analysis.json (12 deterministic controls)
  * lets named approvers approve or reject a draft (interactive terminal only)
  * proves every approval from the audit log, not from the draft file

Approval evidence
-----------------
A draft's `status:` line is only a label. What counts is the audit log: each
approval is logged with a SHA-256 fingerprint of the email's content (recipients,
subject, invoices, amount and body). A draft is approved only if the hash-chained
log holds enough approvals for that exact fingerprint. So:
  * hand-editing `status: APPROVED` into a file is caught (no matching log entry)
  * editing an email after it was approved is caught (fingerprint no longer matches)

There is deliberately NO send function anywhere in this repo. Approved drafts are
copied to approved/ for a person to send from their own mail client.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from . import audit, config as C

REQUIRED_FIELDS = ["customer_id", "run_id", "tier", "status", "to", "subject", "invoices",
                   "amount_requested"]
CONTENT_FIELDS = ["customer_id", "run_id", "tier", "to", "cc", "subject", "invoices",
                  "amount_requested"]
VALID_STATUSES = {"PENDING_APPROVAL", "PENDING_SECOND_APPROVAL", "APPROVED", "REJECTED"}
OPEN_STATUSES = {"PENDING_APPROVAL", "PENDING_SECOND_APPROVAL"}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL_RE = re.compile(r"https?://|www\.", re.I)
PHONE_RE = re.compile(r"(?<![\w$])\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b")
MONEY_RE = re.compile(r"\$\d[\d,]*(?:\.\d{2})?")
INVOICE_RE = re.compile(r"\bINV-[\w-]+")


# ------------------------------------------------------------- parsing -------
def parse_draft(path: Path) -> tuple[dict, str]:
    text = path.read_text()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValueError(f"{path.name}: missing front matter block")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, m.group(2)


def write_draft(path: Path, meta: dict, body: str) -> None:
    head = "\n".join(f"{k}: {v}" for k, v in meta.items())
    path.write_text(f"---\n{head}\n---\n{body}")


def content_hash(meta: dict, body: str) -> str:
    """Fingerprint of what the customer would receive. Status/approver fields are
    excluded, so recording an approval does not change the fingerprint."""
    payload = {k: meta.get(k, "") for k in CONTENT_FIELDS}
    payload["body"] = body
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def _money(x: float) -> str:
    return f"${x:,.2f}"


def _split(v: str) -> list[str]:
    return [s.strip() for s in v.split(",") if s.strip()]


def _cust(analysis: dict, cid: str) -> dict | None:
    return next((c for c in analysis["customers"] if c["customer_id"] == cid), None)


def approvals_required(cust: dict, tier: str) -> int:
    return 2 if (tier in C.TWO_PERSON_TIERS or cust.get("hold_recommended")) else 1


# ------------------------------------------------------- approval evidence ----
def _events(run_dir: Path) -> list[dict]:
    if not (Path(run_dir) / "audit_log.jsonl").exists():
        return []
    ok, msg = audit.verify(run_dir)
    if not ok:
        raise ValueError(f"audit log failed verification ({msg}); no approval can be trusted")
    return audit.events(run_dir)


def recorded_approvals(run_dir: Path, customer_id: str, chash: str) -> list[dict]:
    return [e["details"] for e in _events(run_dir)
            if e["event"] == "approval_recorded"
            and e["details"].get("customer_id") == customer_id
            and e["details"].get("content_hash") == chash]


def evidence_errors(path: Path, analysis: dict, meta: dict, body: str) -> list[str]:
    """Check that the draft's status is backed by the audit log."""
    status = meta.get("status")
    if status == "PENDING_APPROVAL":
        return []
    run_dir = path.parent.parent
    cid, chash = meta.get("customer_id", path.stem), content_hash(meta, body)
    try:
        events = _events(run_dir)
    except ValueError as e:
        return [str(e)]

    if status == "REJECTED":
        if not any(e["event"] == "draft_rejected" and e["details"].get("customer_id") == cid
                   for e in events):
            return ["status REJECTED is not backed by a rejection in the audit log"]
        return []

    approvals = [e["details"] for e in events if e["event"] == "approval_recorded"
                 and e["details"].get("customer_id") == cid
                 and e["details"].get("content_hash") == chash]
    if not approvals:
        return ["approval not evidenced in the audit log: the status was edited by hand, "
                "or the email changed after it was approved"]
    if status == "APPROVED":
        cust = _cust(analysis, cid) or {}
        need = approvals_required(cust, meta.get("tier", ""))
        if len({a["approver"] for a in approvals}) < need:
            return [f"APPROVED needs {need} different approvers in the audit log, "
                    f"found {len(approvals)}"]
    return []


# ---------------------------------------------------------- validation -------
def validate_draft(path: Path, analysis: dict) -> list[str]:
    """Return a list of control failures for one draft (empty list = pass)."""
    errors: list[str] = []
    try:
        meta, body = parse_draft(path)
    except ValueError as e:
        return [str(e)]

    cid = meta.get("customer_id") or path.stem
    cust = _cust(analysis, cid)
    if cust is None:
        return [f"unknown customer {cid}"]

    # C1: only DUN customers get collection emails (checked first - it overrides everything)
    if cust["action"] == "DISPUTE":
        errors.append("customer is dispute-only: route to dispute handling, do not send a dunning email")
    elif cust["action"] == "NO_ACTION":
        errors.append("customer has nothing past due: no collection email allowed")

    missing = [f for f in REQUIRED_FIELDS if not meta.get(f)]
    if missing:
        return errors + [f"missing field '{f}'" for f in missing]

    if meta["run_id"] != analysis["run_id"]:
        errors.append(f"run_id {meta['run_id']} does not match analysis run {analysis['run_id']}")

    # C2: tone tier must match the deterministic tier
    if cust["tier"] and meta["tier"] != cust["tier"]:
        errors.append(f"tier '{meta['tier']}' does not match computed tier '{cust['tier']}'")

    # C3: only undisputed past-due invoices may be requested
    listed = _split(meta["invoices"])
    bad = [i for i in listed if i not in cust["dunnable_invoice_ids"]]
    if bad:
        errors.append(f"invoices not eligible for dunning: {bad}")

    # C4: disputed invoice numbers must not appear anywhere in the email
    full_text = path.read_text()
    leaked = [i for i in cust["disputed_invoice_ids"] if i in full_text]
    if leaked:
        errors.append(f"disputed invoice(s) referenced in draft: {leaked}")

    # C5: amount requested must tie to the listed invoices, and appear in the body
    inv_amounts = {i["invoice_id"]: i["open_amount"] for i in cust["invoices"]}
    expected = round(sum(inv_amounts.get(i, 0) for i in listed), 2)
    try:
        requested = round(float(meta["amount_requested"].replace(",", "").replace("$", "")), 2)
    except ValueError:
        requested = None
    if requested is None or abs(requested - expected) > 0.01:
        errors.append(f"amount_requested {meta['amount_requested']} != sum of listed invoices {expected:.2f}")
    elif _money(expected) not in body:
        errors.append(f"body does not state the amount requested ({_money(expected)})")

    # C6: every listed invoice number must appear in the body
    missing_in_body = [i for i in listed if i not in body]
    if missing_in_body:
        errors.append(f"listed invoices not mentioned in body: {missing_in_body}")

    # C7: recipients
    if meta["to"] != cust["ar_contact_email"]:
        errors.append(f"'to' must be the customer AR contact {cust['ar_contact_email']}")
    if meta["tier"] in ("escalation", "final") and cust["account_owner_email"] not in meta.get("cc", ""):
        errors.append(f"tier '{meta['tier']}' must cc the account owner {cust['account_owner_email']}")
    allowed_cc = {cust["account_owner_email"], C.AR_MAILBOX}
    stray_cc = [e for e in _split(meta.get("cc", "")) if e not in allowed_cc]
    if stray_cc:
        errors.append(f"cc may only include the account owner or the AR mailbox, found {stray_cc}")

    # C8: hold language must match the hold recommendation
    mentions_hold = re.search(r"\bhold\b", body, re.I) is not None
    if cust["hold_recommended"] and not mentions_hold:
        errors.append("credit hold is recommended but the draft does not mention it")
    if not cust["hold_recommended"] and mentions_hold:
        errors.append("draft threatens a credit hold that policy does not support")

    # C9: no legal threats, fees, interest or pressure language
    found = [p for p in C.PROHIBITED_PHRASES if p in body.lower()]
    if found:
        errors.append(f"prohibited language (threats, fees and legal escalation are human decisions): {found}")

    # C10: status discipline + approval evidence from the audit log
    if meta["status"] not in VALID_STATUSES:
        errors.append(f"invalid status {meta['status']}")
    elif meta.get("drafted_by", "").lower() in {a.strip().lower() for a in
                                                 _split(meta.get("approved_by", ""))}:
        errors.append("drafter cannot approve their own draft")
    else:
        errors += evidence_errors(path, analysis, meta, body)

    # C11: no payment/bank details, links, phone numbers or unknown contacts (fraud guard)
    scan = INVOICE_RE.sub(" ", body)
    hits = [p for p in C.PAYMENT_DETAIL_PATTERNS if re.search(p, scan, re.I)]
    if hits:
        errors.append("payment or bank details in draft (payment-redirection risk); "
                      "remittance instructions are never changed by email")
    if URL_RE.search(scan):
        errors.append("links are not allowed in collection emails")
    if PHONE_RE.search(scan):
        errors.append("phone numbers are not allowed in collection emails")
    allowed_emails = {C.AR_MAILBOX, cust["account_owner_email"]}
    stray = sorted({e for e in EMAIL_RE.findall(scan) if e not in allowed_emails})
    if stray:
        errors.append(f"unknown email addresses in body: {stray}")

    # C12: every dollar figure in the body must be the total or a listed invoice amount
    allowed_amounts = {_money(expected)} | {_money(inv_amounts[i]) for i in listed if i in inv_amounts}
    stray_amounts = sorted({m for m in MONEY_RE.findall(body) if m not in allowed_amounts})
    if stray_amounts:
        errors.append(f"amounts in body that do not tie to the listed invoices: {stray_amounts}")

    return errors


def validate_queue(run_dir: Path, analysis: dict, log: bool = True) -> dict:
    q = Path(run_dir) / "review_queue"
    drafts = sorted(q.glob("*.md")) if q.exists() else []
    results = {p.stem: validate_draft(p, analysis) for p in drafts}
    drafted = set(results)
    missing = [cid for cid in analysis["worklist"] if cid not in drafted]
    summary = {
        "drafts": len(drafts),
        "passed": sum(not e for e in results.values()),
        "failed": {k: v for k, v in results.items() if v},
        "worklist_without_draft": missing,
    }
    if log:
        audit.log(run_dir, "queue_validated", passed=summary["passed"],
                  failed=list(summary["failed"]), missing=missing)
    return summary


def verify_approved(run_dir: Path, analysis: dict) -> dict[str, list[str]]:
    """Re-prove every approved email against the audit log, including the copies
    in approved/. Returns {file: [problems]} for anything that fails."""
    run_dir = Path(run_dir)
    problems: dict[str, list[str]] = {}
    for folder in ("review_queue", "approved"):
        for p in sorted((run_dir / folder).glob("*.md")) if (run_dir / folder).exists() else []:
            meta, body = parse_draft(p)
            if folder == "approved" and meta.get("status") != "APPROVED":
                problems[f"{folder}/{p.name}"] = ["file in approved/ is not marked APPROVED"]
                continue
            if meta.get("status") != "APPROVED":
                continue
            errs = evidence_errors(run_dir / "review_queue" / p.name if folder == "approved" else p,
                                   analysis, meta, body)
            if errs:
                problems[f"{folder}/{p.name}"] = errs
    return problems


# -------------------------------------------------- approve / reject ---------
def _check_approver(by: str) -> str:
    if by not in C.APPROVERS:
        raise ValueError(f"'{by}' is not an authorized approver. Approvers are listed in "
                         f"collections_agent/config.py (APPROVERS): {', '.join(C.APPROVERS)}")
    return C.APPROVERS[by]


def _load_open_draft(run_dir: Path, customer_id: str) -> tuple[Path, dict, str]:
    path = Path(run_dir) / "review_queue" / f"{customer_id}.md"
    if not path.exists():
        raise FileNotFoundError(f"No draft for {customer_id} in {path.parent}")
    meta, body = parse_draft(path)
    if meta.get("status") not in OPEN_STATUSES:
        raise ValueError(f"{customer_id} is {meta.get('status')}, not awaiting approval")
    return path, meta, body


def approve(run_dir: Path, analysis: dict, customer_id: str, by: str) -> Path:
    run_dir = Path(run_dir)
    role = _check_approver(by)
    path, meta, body = _load_open_draft(run_dir, customer_id)

    errs = validate_draft(path, analysis)
    if errs:
        audit.log(run_dir, "approval_blocked", actor=by, customer_id=customer_id, errors=errs)
        raise ValueError("Draft fails controls, cannot approve:\n  - " + "\n  - ".join(errs))
    if meta.get("drafted_by", "").lower() == by.lower():
        raise ValueError("The drafter cannot approve their own draft")

    chash = content_hash(meta, body)
    prior = recorded_approvals(run_dir, customer_id, chash)
    if by in {a["approver"] for a in prior}:
        raise ValueError(f"{by} has already approved this draft; a different approver is required")

    need = approvals_required(_cust(analysis, customer_id), meta["tier"])
    approvers = [a["approver"] for a in prior] + [by]
    if len(approvers) >= need and need > 1 and not any(
            C.APPROVERS.get(a) in C.SENIOR_ROLES for a in approvers):
        raise ValueError(f"{meta['tier']} notices and credit-hold emails need an approver with role "
                         f"{' or '.join(sorted(C.SENIOR_ROLES))}")

    audit.log(run_dir, "approval_recorded", actor=by, customer_id=customer_id, approver=by,
              role=role, content_hash=chash, step=len(approvers), required=need)

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if len(approvers) < need:
        meta["status"] = "PENDING_SECOND_APPROVAL"
        meta["first_approved_by"] = by
        meta["first_approved_at"] = now
        write_draft(path, meta, body)
        return path

    meta["status"] = "APPROVED"
    meta["approved_by"] = ", ".join(approvers)
    meta["approved_at"] = now
    meta["content_sha256"] = chash
    write_draft(path, meta, body)
    dest = run_dir / "approved"
    dest.mkdir(exist_ok=True)
    shutil.copy(path, dest / path.name)
    audit.log(run_dir, "draft_approved", actor=by, customer_id=customer_id, approvers=approvers,
              tier=meta["tier"], amount_requested=meta["amount_requested"], content_hash=chash)
    return path


def reject(run_dir: Path, analysis: dict, customer_id: str, by: str, reason: str) -> Path:
    run_dir = Path(run_dir)
    _check_approver(by)
    path, meta, body = _load_open_draft(run_dir, customer_id)
    meta["status"] = "REJECTED"
    meta["rejected_by"] = by
    meta["rejected_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    meta["rejection_reason"] = reason
    write_draft(path, meta, body)
    audit.log(run_dir, "draft_rejected", actor=by, customer_id=customer_id, tier=meta["tier"],
              content_hash=content_hash(meta, body), reason=reason)
    return path


def load_analysis(run_dir: Path) -> dict:
    return json.loads((Path(run_dir) / "analysis.json").read_text())
