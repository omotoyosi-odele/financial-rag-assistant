"""Deterministic checks of selected quotes, not semantic entailment."""

from decimal import Decimal, InvalidOperation
import re

MIN_QUOTE_LENGTH = 25
_NUMBER = re.compile(
    r"(?<![\d,])[-+−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
)
_LIST_NUMBER = re.compile(r"^\s*\d+[.)]\s+", re.MULTILINE)


def normalize_text(text):
    return " ".join(text.split())


def valid_quote(quote, text):
    quote = normalize_text(quote)
    return len(quote) >= MIN_QUOTE_LENGTH and quote in normalize_text(text)


def numbers_in_text(text, *, answer=False):
    if answer:
        # Ordered-list formatting is not a factual numeric claim.
        text = _LIST_NUMBER.sub("", text)
    values = set()
    for match in _NUMBER.finditer(text):
        try:
            values.add(Decimal(match.group().replace(",", "").replace("−", "-")))
        except InvalidOperation:
            continue
    return values


def decimal_value(value):
    try:
        number = Decimal(str(value).replace(",", "").replace("−", "-"))
        return number if number.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def unsupported_numbers(answer, quotes, calculations=()):
    """Require literal numbers or calculator results with quoted operands.

    The model cannot use a calculator response based on unquoted inputs as
    support. This is a numeric-presence test, not verification of meaning,
    currency, period attribution, or all non-numeric claims.
    """
    quoted_numbers = set().union(*(numbers_in_text(q) for q in quotes))
    supported_results = []

    for calculation in calculations:
        if calculation["old_value"] not in quoted_numbers:
            continue
        if calculation["new_value"] not in quoted_numbers:
            continue
        supported_results.append(calculation["result"])

    missing = []
    for number in sorted(numbers_in_text(answer, answer=True)):
        if number in quoted_numbers:
            continue
        # Match results rounded to the number of decimal places displayed,
        # without treating a rounded zero as evidence of a nonzero result.
        precision = Decimal(1).scaleb(min(0, number.as_tuple().exponent))
        if any(
            result == number
            or (number != 0 and result.quantize(precision) == number)
            for result in supported_results
        ):
            continue
        missing.append(str(number))

    return missing


def numbers_supported(answer, quotes, calculations=()):
    return not unsupported_numbers(answer, quotes, calculations)
