"""Deterministic, explainable information extraction for SupportIQ.

This module intentionally has no FastAPI, database, spaCy, or model dependency.
All returned offsets are zero-based Python Unicode-codepoint offsets into the
original, unchanged input string. Detection is evidence extraction only: it does
not assign intent, category, priority, severity, polarity, or business actions.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

EXTRACTOR_VERSION = "rules-v1.0.0"
MAX_TEXT_LENGTH = 5000

# Controlled business vocabulary based on SupportIQ's blueprint. Aliases map to
# a stable canonical object type; matching is case-insensitive and span-preserving.
BUSINESS_OBJECT_ALIASES: dict[str, tuple[str, ...]] = {
    "PAYMENT": ("payment", "payments", "paid", "charge", "charges", "charged", "billing"),
    "TRANSACTION": ("transaction", "transactions", "txn"),
    "REFUND": ("refund", "refunds", "refunded", "reimbursement"),
    "ORDER": ("order", "orders", "purchase", "purchases"),
    "INVOICE": ("invoice", "invoices"),
    "PAYMENT_CARD": ("credit card", "debit card"),
    "BANK_ACCOUNT": ("bank account", "bank accounts"),
    "SHIPPING_ADDRESS": ("shipping address", "delivery address"),
    "DELIVERY": ("delivery", "deliveries", "shipment", "shipments", "package", "parcel"),
}

_IDENTIFIER_VALUE = r"(?P<value>[A-Z0-9][A-Z0-9_-]{1,30}[A-Z0-9])"
_IDENTIFIER_PATTERNS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    (
        "TRANSACTION_ID",
        "transaction_id_labelled",
        re.compile(
            rf"\b(?:transaction|txn|payment)\s*(?:id|number|no\.?|reference|ref)\s*(?:is\s*)?[:#-]?\s*{_IDENTIFIER_VALUE}\b",
            re.IGNORECASE,
        ),
    ),
    (
        "ORDER_ID",
        "order_id_labelled",
        re.compile(
            rf"\border\s*(?:id|number|no\.?|#)\s*(?:is\s*)?[:#-]?\s*{_IDENTIFIER_VALUE}\b",
            re.IGNORECASE,
        ),
    ),
    (
        "INVOICE_ID",
        "invoice_id_labelled",
        re.compile(
            rf"\binvoice\s*(?:id|number|no\.?|#)\s*(?:is\s*)?[:#-]?\s*{_IDENTIFIER_VALUE}\b",
            re.IGNORECASE,
        ),
    ),
)

_AMOUNT_NUMBER = r"(?P<amount>(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)"
_AMOUNT_PREFIX = re.compile(
    rf"(?<![\w])(?P<currency>US\$|₹|\$|€|£|INR\b|USD\b|EUR\b|GBP\b|Rs\.(?=\s)|Rs\b)\s*{_AMOUNT_NUMBER}(?![\w])",
    re.IGNORECASE,
)
_AMOUNT_SUFFIX = re.compile(
    rf"(?<![\w]){_AMOUNT_NUMBER}\s*(?P<currency>INR\b|USD\b|EUR\b|GBP\b|rupees?\b|dollars?\b|euros?\b|pounds?\b)(?![\w])",
    re.IGNORECASE,
)

_MONTHS = (
    "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    "jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
)
_DATE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("date_iso_ymd", re.compile(r"(?<!\d)(?P<date>\d{4}-\d{2}-\d{2})(?!\d)")),
    ("date_dmy_numeric", re.compile(r"(?<!\d)(?P<date>\d{1,2}[./-]\d{1,2}[./-]\d{4})(?!\d)")),
    (
        "date_dmy_month_name",
        re.compile(rf"\b(?P<date>\d{{1,2}}\s+(?:{_MONTHS})\s+\d{{4}})\b", re.IGNORECASE),
    ),
    (
        "date_mdy_month_name",
        re.compile(rf"\b(?P<date>(?:{_MONTHS})\s+\d{{1,2}},?\s+\d{{4}})\b", re.IGNORECASE),
    ),
)

_SIGNAL_PATTERNS: dict[str, tuple[re.Pattern[str], ...]] = {
    "DUPLICATE_CHARGE": (
        re.compile(r"\bduplicate\s+charge\b", re.IGNORECASE),
        re.compile(r"\bcharged\s+(?:twice|two\s+times|more\s+than\s+once)\b", re.IGNORECASE),
        re.compile(r"\bdouble[- ]charged\b", re.IGNORECASE),
        re.compile(r"\b(?:same\s+)?amount\s+(?:was\s+)?charged\s+twice\b", re.IGNORECASE),
    ),
    "PAYMENT_PENDING": (
        re.compile(r"\b(?:payment|transaction)\s+(?:is\s+)?(?:still\s+)?pending\b", re.IGNORECASE),
        re.compile(r"\bpending\s+(?:payment|transaction)\b", re.IGNORECASE),
    ),
    "REFUND_PENDING": (
        re.compile(r"\brefund\s+(?:is\s+)?(?:still\s+)?pending\b", re.IGNORECASE),
        re.compile(r"\bwaiting\s+for\s+(?:my\s+)?refund\b", re.IGNORECASE),
        re.compile(r"\brefund\s+(?:has\s+)?not\s+(?:been\s+)?received\b", re.IGNORECASE),
    ),
    "REFUND_REQUESTED": (
        re.compile(r"\b(?:request(?:ing)?|want|need|please\s+issue|issue)\s+(?:a\s+)?refund\b", re.IGNORECASE),
        re.compile(r"\bplease\s+refund\s+(?:me|my\s+payment)\b", re.IGNORECASE),
    ),
    "DELIVERY_DELAY": (
        re.compile(r"\b(?:delivery|shipment|package|parcel)\s+(?:is\s+)?(?:late|delayed)\b", re.IGNORECASE),
        re.compile(r"\b(?:has|have)\s+not\s+arrived\b", re.IGNORECASE),
        re.compile(r"\bnot\s+delivered\b", re.IGNORECASE),
    ),
    "ORDER_TRACKING": (
        re.compile(r"\b(?:track|tracking)\s+(?:my\s+)?order\b", re.IGNORECASE),
        re.compile(r"\bwhere\s+is\s+my\s+order\b", re.IGNORECASE),
        re.compile(r"\border\s+status\b", re.IGNORECASE),
    ),
    "ACCOUNT_ACCESS_ISSUE": (
        re.compile(r"\b(?:cannot|can't|unable\s+to)\s+(?:log\s+in|sign\s+in|login)\b", re.IGNORECASE),
        re.compile(r"\bforgot\s+(?:my\s+)?password\b", re.IGNORECASE),
    ),
    "UNAUTHORIZED_ACCESS": (
        re.compile(r"\bunauthori[sz]ed\s+access\b", re.IGNORECASE),
        re.compile(r"\b(?:my\s+)?account\s+(?:was\s+)?hacked\b", re.IGNORECASE),
        re.compile(r"\bsuspicious\s+login\b", re.IGNORECASE),
    ),
    "CANCELLATION_REQUESTED": (
        re.compile(r"\bcancel\s+(?:my\s+)?order\b", re.IGNORECASE),
        re.compile(r"\brequest\s+(?:to\s+)?cancel\s+(?:my\s+)?order\b", re.IGNORECASE),
    ),
}

_WARNING_MESSAGES = [
    "Offsets are zero-based Python Unicode-codepoint positions in the exact original input.",
    "Signals are lexical evidence only; negation, resolution, severity, priority, and business decisions are not inferred.",
    "Payment-card and bank-account numbers are not extracted. Long digit-only identifier candidates are skipped.",
    "Only dates with an explicit four-digit year are extracted; numeric dates are interpreted as DD/MM/YYYY.",
]


def _business_object_matches(text: str) -> list[dict[str, Any]]:
    matches: list[dict[str, Any]] = []
    for canonical, aliases in BUSINESS_OBJECT_ALIASES.items():
        for alias in aliases:
            pattern = re.compile(rf"(?<!\w){re.escape(alias)}(?!\w)", re.IGNORECASE)
            for match in pattern.finditer(text):
                matches.append(
                    {
                        "entity_type": "BUSINESS_OBJECT",
                        "canonical_value": canonical,
                        "matched_text": match.group(0),
                        "start": match.start(),
                        "end": match.end(),
                    }
                )
    unique = {
        (item["canonical_value"], item["start"], item["end"]): item
        for item in matches
    }
    return sorted(unique.values(), key=lambda item: (item["start"], item["end"], item["canonical_value"]))


def _identifier_slots(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, int, int]] = set()
    for slot_type, pattern_id, pattern in _IDENTIFIER_PATTERNS:
        for match in pattern.finditer(text):
            value = match.group("value")
            digits_only = value.isdigit()
            digits_with_separators = value.replace("-", "").replace("_", "").isdigit()
            digit_count = sum(character.isdigit() for character in value)
            # Conservative privacy guard: do not return long numeric strings,
            # including hyphen/underscore separated forms, that could be payment-card/account identifiers.
            if (digits_only or digits_with_separators) and 13 <= digit_count <= 19:
                continue
            start, end = match.span("value")
            key = (slot_type, start, end)
            if key in seen:
                continue
            seen.add(key)
            results.append(
                {
                    "slot_type": slot_type,
                    "text": value,
                    "normalized_value": value.upper(),
                    "pattern_id": pattern_id,
                    "start": start,
                    "end": end,
                }
            )
    return results


def _currency_code(raw: str) -> str:
    normalized = raw.strip().lower().replace(".", "")
    if normalized in {"₹", "inr", "rs", "rupee", "rupees"}:
        return "INR"
    if normalized in {"$", "us$", "usd", "dollar", "dollars"}:
        return "USD"
    if normalized in {"€", "eur", "euro", "euros"}:
        return "EUR"
    if normalized in {"£", "gbp", "pound", "pounds"}:
        return "GBP"
    raise ValueError("Unsupported currency token")


def _format_amount(raw_amount: str, raw_currency: str) -> str | None:
    try:
        amount = Decimal(raw_amount.replace(",", ""))
        if not amount.is_finite() or amount < 0:
            return None
        code = _currency_code(raw_currency)
        return f"{code} {amount:.2f}"
    except (InvalidOperation, ValueError):
        return None


def _amount_slots(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen: set[tuple[int, int]] = set()
    for pattern_id, pattern in (("amount_currency_prefix", _AMOUNT_PREFIX), ("amount_currency_suffix", _AMOUNT_SUFFIX)):
        for match in pattern.finditer(text):
            normalized = _format_amount(match.group("amount"), match.group("currency"))
            if normalized is None:
                continue
            start, end = match.span(0)
            if (start, end) in seen:
                continue
            seen.add((start, end))
            results.append(
                {
                    "slot_type": "AMOUNT",
                    "text": match.group(0),
                    "normalized_value": normalized,
                    "pattern_id": pattern_id,
                    "start": start,
                    "end": end,
                }
            )
    return results


def _parse_explicit_date(raw: str, pattern_id: str) -> str | None:
    candidate = raw.strip()
    if pattern_id == "date_iso_ymd":
        formats = ("%Y-%m-%d",)
    elif pattern_id == "date_dmy_numeric":
        # Project locale is India; numeric dates are deliberately day-first.
        formats = ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y")
    else:
        formats = ("%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y")
    for fmt in formats:
        try:
            return datetime.strptime(candidate, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _date_slots(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen: set[tuple[int, int]] = set()
    for pattern_id, pattern in _DATE_PATTERNS:
        for match in pattern.finditer(text):
            raw = match.group("date")
            normalized = _parse_explicit_date(raw, pattern_id)
            if normalized is None:
                continue
            start, end = match.span("date")
            if (start, end) in seen:
                continue
            seen.add((start, end))
            results.append(
                {
                    "slot_type": "DATE",
                    "text": raw,
                    "normalized_value": normalized,
                    "pattern_id": pattern_id,
                    "start": start,
                    "end": end,
                }
            )
    return results




def _is_refund_policy_question(text: str, start: int, end: int) -> bool:
    """Identify policy/eligibility questions containing 'request a refund'.

    This deliberately does not suppress separate explicit signals such as
    'I want a refund' or 'Please issue a refund'.
    """
    left_boundaries = [
        text.rfind(".", 0, start),
        text.rfind("?", 0, start),
        text.rfind("!", 0, start),
        text.rfind("\n", 0, start),
    ]
    sentence_start = max(left_boundaries) + 1

    right_boundaries = [
        position
        for token in (".", "?", "!", "\n")
        if (position := text.find(token, end)) >= 0
    ]
    sentence_end = min(right_boundaries) if right_boundaries else len(text)

    sentence = text[sentence_start:sentence_end]

    policy_question_patterns = (
        r"\b(?:in\s+)?(?:what|which)\s+"
        r"(?:cases|circumstances|situations|conditions)\b",

        r"\bunder\s+what\s+(?:conditions|circumstances)\b",

        r"\b(?:when|how)\s+can\s+(?:i|we)\s+request\b",

        r"\bcan\s+(?:i|we)\s+request\b",

        r"\bcould\s+(?:i|we)\s+request\b",

        r"\b(?:am\s+i|are\s+we)\s+eligible\s+to\s+request\b",

        r"\b(?:what|which)\s+(?:is|are)\s+(?:the\s+)?"
        r"(?:refund\s+)?(?:policy|eligibility)\b",
    )

    return any(
        re.search(pattern, sentence, re.IGNORECASE)
        for pattern in policy_question_patterns
    )

def _signal_matches(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, int, int]] = set()
    for signal_code, patterns in _SIGNAL_PATTERNS.items():
        for pattern in patterns:
            for match in pattern.finditer(text):
                if (
                    signal_code == "REFUND_REQUESTED"
                    and match.group(0).lower().startswith("request")
                    and _is_refund_policy_question(text, *match.span(0))
                ):
                    continue
                start, end = match.span(0)
                key = (signal_code, start, end)
                if key in seen:
                    continue
                seen.add(key)
                results.append(
                    {
                        "signal_code": signal_code,
                        "matched_text": match.group(0),
                        "start": start,
                        "end": end,
                    }
                )
    return sorted(results, key=lambda item: (item["start"], item["end"], item["signal_code"]))


def extract_information(text: str) -> dict[str, Any]:
    """Extract business objects, labelled slots, and textual signal evidence."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not text.strip():
        raise ValueError("text must contain at least one non-whitespace character")
    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"text must not exceed {MAX_TEXT_LENGTH} characters")

    business_objects = _business_object_matches(text)
    slots = _identifier_slots(text) + _amount_slots(text) + _date_slots(text)
    slots.sort(key=lambda item: (item["start"], item["end"], item["slot_type"]))
    signals = _signal_matches(text)

    return {
        "extractor_version": EXTRACTOR_VERSION,
        "business_objects": business_objects,
        "slots": slots,
        "signals": signals,
        "counts": {
            "business_objects": len(business_objects),
            "structured_slots": len(slots),
            "signals": len(signals),
        },
        "warnings": list(_WARNING_MESSAGES),
        "note": (
            "Rule-based evidence extraction only. No intent refinement, category mapping, "
            "priority assignment, polarity assessment, or automated business action is performed."
        ),
    }
