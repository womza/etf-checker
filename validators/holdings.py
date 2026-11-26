"""Holdings validations (REQ-002): row count and "as of" date."""

from collections import Counter
from datetime import date

from scraper.details import EtfDetails
from validators.common import FieldResult, Status, check_date, new_reasons, parse_site_date, resolve


def validate_holdings(details: EtfDetails, run_date: date, max_age: int) -> FieldResult:
    if details.holdings_rows is None:
        return FieldResult(Status.MISSING, ["holdings table not available"])
    if details.holdings_date is None:
        return FieldResult(Status.MISSING, ["holdings 'As of' date not available"])

    reasons = new_reasons()
    if details.holdings_rows == 0:
        reasons[Status.INCORRECT].append("holdings table has no rows")
    check_date("Holdings", details.holdings_date, run_date, max_age, reasons)
    return resolve(reasons)


def find_holdings_date_outliers(dates: list[str | None]) -> tuple[str | None, list[int]]:
    """Cross-ETF rule: every ETF should share the same holdings date.

    `dates` holds each ETF's holdings date text (None when not available; those are
    not counted, they are already MISSING). The reference is the most common date
    (the most recent one on a tie). Returns (reference, indexes of ETFs that differ).
    """

    def key(text: str):
        return parse_site_date(text) or text.strip()

    present = [text for text in dates if text]
    if not present:
        return None, []
    counts = Counter(key(text) for text in present)
    top = max(counts.values())
    leaders = [k for k, n in counts.items() if n == top]
    # prefer the most recent parsable date on a tie
    reference_key = max(leaders, key=lambda k: (isinstance(k, date), k if isinstance(k, date) else date.min))
    reference = next(text for text in present if key(text) == reference_key)
    outliers = [i for i, text in enumerate(dates) if text and key(text) != reference_key]
    return reference, outliers
