"""Policy thresholds. Every number the engine uses to make a call lives here,
so a controller can review (and change) collections policy in one place."""

# --- Aging buckets: (label, min days past due, max days past due) -------------
BUCKETS = [
    ("current", None, 0),
    ("1-30", 1, 30),
    ("31-60", 31, 60),
    ("61-90", 61, 90),
    ("90+", 91, None),
]

# --- Email tone tiers, keyed by the oldest undisputed past-due invoice -------
# (tier id, min days past due, max days past due, display name)
TIERS = [
    ("friendly", 1, 30, "Friendly reminder"),
    ("firm", 31, 60, "Firm follow-up"),
    ("escalation", 61, 90, "Escalation to account owner / finance leader"),
    ("final", 91, None, "Final notice / credit hold recommendation"),
]

# --- Payment-behavior trend ---------------------------------------------------
TREND_RECENT_WINDOW_DAYS = 90       # payments received in the last 90 days = "recent"
TREND_LOOKBACK_DAYS = 365           # baseline = payments 91-365 days before as-of
TREND_MIN_BASELINE_PAYMENTS = 3     # fewer than this -> "insufficient history"
DETERIORATING_DELTA_DAYS = 10       # recent avg days late - baseline avg >= this -> flag
IMPROVING_DELTA_DAYS = -10
CHRONIC_LATE_DAYS = 30              # recent avg days late >= this (and not deteriorating)

# --- Risk score weights (sum = 100) -------------------------------------------
RISK_WEIGHTS = {
    "aging_severity": 30,   # share of open balance 61+ days past due
    "max_days_past_due": 20,  # oldest undisputed past-due item, capped at 120 days
    "trend": 20,            # deterioration delta, capped at 30 days
    "credit_utilization": 15,  # open AR / credit limit, capped at 150%
    "chronic_lateness": 10,  # recent avg days late, capped at 60 days
    "open_dispute": 5,      # any open dispute
}
RISK_BANDS = [("High", 45), ("Medium", 25), ("Low", 0)]

# --- Hold recommendation ------------------------------------------------------
HOLD_UTILIZATION = 1.00             # over 100% of credit limit ...
HOLD_MIN_DAYS_PAST_DUE = 61         # ... and something 61+ days past due

# --- Expected-loss reserve rates by bucket ------------------------------------
# Used for the expected-loss metric AND to rank the worklist (priority value).
RESERVE_RATES = {"current": 0.00, "1-30": 0.02, "31-60": 0.10, "61-90": 0.25, "90+": 0.50}

# --- DSO -----------------------------------------------------------------------
DSO_SALES_WINDOW_DAYS = 90
DSO_TREND_MONTHS = 6

# --- Approval policy ------------------------------------------------------------
# Only these people may approve or reject drafts (name -> role). Editing this list
# is a policy change: it changes policy_hash, which is logged on every run.
APPROVERS = {
    "Jordan Blake": "ar_specialist",
    "Avery Chen": "ar_manager",
    "Sam Rivera": "controller",
}
SENIOR_ROLES = {"ar_manager", "controller"}
# Two different approvers (at least one senior) for these tiers and for any draft
# that mentions a credit hold. Everything else needs one approver.
TWO_PERSON_TIERS = {"final"}

# --- Draft content rules ----------------------------------------------------------
AR_MAILBOX = "ar@luminastreaming.example"   # the only Lumina address a draft may show
PROHIBITED_PHRASES = [
    # legal / third-party threats: a human decision, never in an agent draft
    "legal action", "lawsuit", "attorney", "collection agency", "collections agency",
    "credit bureau", "litigation", "sue ",
    # fees, interest and pressure language the tone guide forbids
    "late fee", "late charge", "interest charge", "interest will", "penalty", "final warning",
]
# Payment-redirection fraud: drafts must never carry bank or remittance instructions.
PAYMENT_DETAIL_PATTERNS = [
    r"\brouting (number|no\.?)\b", r"\baccount (number|no\.?)\b", r"\biban\b", r"\bswift\b",
    r"\bbic\b", r"\bsort code\b", r"\bwire (to|transfer|instructions)\b", r"\bach\b",
    r"\bbank (details|account|information|instructions)\b", r"\bnew bank\b",
    r"\bupdated? (bank|payment|remittance) (details|instructions|information)\b",
    r"\bremit(tance)? (to|address)\b", r"\bbeneficiary\b",
]
