"""Load and validate the four input files. Fails loudly on bad data rather than
guessing - a collections run on a broken aging report should not happen."""
from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

REQUIRED = {
    "customer_master.csv": ["customer_id", "customer_name", "segment", "credit_limit",
                            "payment_terms_days", "account_owner", "account_owner_email",
                            "ar_contact_email"],
    "ar_aging.csv": ["customer_id", "invoice_id", "invoice_date", "due_date",
                     "original_amount", "open_amount"],
    "payment_history.csv": ["customer_id", "invoice_id", "invoice_date", "due_date",
                            "invoice_amount", "paid_date", "paid_amount"],
    "disputes.csv": ["dispute_id", "customer_id", "invoice_id", "reason",
                     "disputed_amount", "status"],
}


class DataError(ValueError):
    pass


@dataclass
class Dataset:
    customers: dict[str, dict]
    open_invoices: list[dict]
    history: list[dict]
    disputes: list[dict]
    file_hashes: dict[str, str] = field(default_factory=dict)

    @property
    def open_dispute_invoice_ids(self) -> set[str]:
        return {d["invoice_id"] for d in self.disputes if d["status"].lower() == "open"}


def _read(path: Path) -> list[dict]:
    if not path.exists():
        raise DataError(f"Missing input file: {path}")
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    missing = [c for c in REQUIRED[path.name] if rows and c not in rows[0]]
    if missing:
        raise DataError(f"{path.name} is missing columns: {missing}")
    return rows


def _num(row: dict, col: str, file: str, key: str) -> float:
    try:
        return float(row[col])
    except (TypeError, ValueError):
        raise DataError(f"{file}: {key} has a non-numeric {col} ({row[col]!r})") from None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(data_dir: str | Path) -> Dataset:
    d = Path(data_dir)
    cust_rows = _read(d / "customer_master.csv")
    customers = {}
    for r in cust_rows:
        if r["customer_id"] in customers:
            raise DataError(f"customer_master.csv: duplicate customer_id {r['customer_id']}")
        r["credit_limit"] = _num(r, "credit_limit", "customer_master.csv", r["customer_id"])
        r["payment_terms_days"] = int(r["payment_terms_days"])
        if r["credit_limit"] < 0 or r["payment_terms_days"] < 0:
            raise DataError(f"customer_master.csv: {r['customer_id']} has a negative limit or terms")
        if "@" not in r["ar_contact_email"] or "@" not in r["account_owner_email"]:
            raise DataError(f"customer_master.csv: {r['customer_id']} has an invalid email address")
        customers[r["customer_id"]] = r

    open_inv = _read(d / "ar_aging.csv")
    for r in open_inv:
        r["invoice_date"] = date.fromisoformat(r["invoice_date"])
        r["due_date"] = date.fromisoformat(r["due_date"])
        r["original_amount"] = _num(r, "original_amount", "ar_aging.csv", r["invoice_id"])
        r["open_amount"] = _num(r, "open_amount", "ar_aging.csv", r["invoice_id"])
        if r["open_amount"] <= 0 or r["original_amount"] <= 0:
            raise DataError(f"ar_aging.csv: {r['invoice_id']} has a zero or negative amount "
                            "(credits and unapplied cash belong in cash application, not collections)")
        if r["due_date"] < r["invoice_date"]:
            raise DataError(f"ar_aging.csv: {r['invoice_id']} is due before it was issued")
        if r["customer_id"] not in customers:
            raise DataError(f"ar_aging.csv: {r['invoice_id']} has unknown customer {r['customer_id']}")
        if r["open_amount"] > r["original_amount"] + 0.005:
            raise DataError(f"ar_aging.csv: {r['invoice_id']} open amount exceeds original amount")

    hist = _read(d / "payment_history.csv")
    for r in hist:
        for k in ("invoice_date", "due_date", "paid_date"):
            r[k] = date.fromisoformat(r[k])
        r["invoice_amount"] = _num(r, "invoice_amount", "payment_history.csv", r["invoice_id"])
        r["paid_amount"] = _num(r, "paid_amount", "payment_history.csv", r["invoice_id"])
        if r["paid_date"] < r["invoice_date"]:
            raise DataError(f"payment_history.csv: {r['invoice_id']} was paid before it was issued")
        if r["customer_id"] not in customers:
            raise DataError(f"payment_history.csv: {r['invoice_id']} has unknown customer {r['customer_id']}")

    disputes = _read(d / "disputes.csv")
    open_ids = {r["invoice_id"] for r in open_inv}
    for r in disputes:
        r["disputed_amount"] = _num(r, "disputed_amount", "disputes.csv", r["dispute_id"])
        if r["disputed_amount"] <= 0:
            raise DataError(f"disputes.csv: {r['dispute_id']} has a zero or negative amount")
        if r["status"].lower() == "open" and r["invoice_id"] not in open_ids:
            raise DataError(f"disputes.csv: {r['dispute_id']} references {r['invoice_id']}, "
                            "which is not on the open AR aging")

    ids = [r["invoice_id"] for r in open_inv]
    if len(ids) != len(set(ids)):
        raise DataError("ar_aging.csv contains duplicate invoice_ids")

    currencies = {r.get("currency", "USD") or "USD" for r in open_inv} | \
                 {r.get("currency", "USD") or "USD" for r in cust_rows}
    if len(currencies) > 1:
        raise DataError(f"mixed currencies {sorted(currencies)}: convert to one currency before running")

    hashes = {name: _sha256(d / name) for name in REQUIRED}
    return Dataset(customers, open_inv, hist, disputes, hashes)
