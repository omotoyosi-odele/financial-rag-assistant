"""Conservative fiscal-year context for selected annual financial evidence.

Only supports a single explicitly labelled fiscal year and one numeric amount.
We do not infer a fiscal period from a PDF's publication year.
"""
import re
from decimal import Decimal

from src.evidence_checks import normalize_text, numbers_in_text

_FISCAL_YEAR = re.compile(r"\bfiscal(?:\s+year)?\s+(20\d{2})\b", re.I)
_YEAR_HEADING = re.compile(r"^\s*(20\d{2})\s+financial\s+results\s+review\s*$", re.I)
_DOLLAR_NUMBER = r"\$\s*(\d+(?:,\d{3})*(?:\.\d+)?)"
_ANNUAL_SENTENCE = re.compile(
    r"^\s*[^$]{1,120}\bfor the year was\s+" + _DOLLAR_NUMBER + r"\b",
    re.I,
)
_TABLE_HEADER = re.compile(
    r"^\s*(?:[^\n]*?,\s*|as at or\s+)?for the year ended\s+"
    r"[A-Za-z]+\s+\d{1,2}\s+"
    r"((?:20\d{2}(?:\(\d+\))?\s*){2,10})$",
    re.I,
)
_DOLLAR_ROW = re.compile(
    r"^\s*[^$\n]{1,150}(?:" + _DOLLAR_NUMBER + r"\s*){2,10}$"
)
_PERIOD_BOUNDARY = re.compile(
    r"\b(?:for the (?:year|quarter|three months|six months|nine months)|"
    r"financial results review|quarterly review)\b", re.I,
)


def _amount(raw):
    return Decimal(raw.replace(",", ""))


def _annual_sentence_support(lines, quote, year, amount):
    for i, line in enumerate(lines):
        header = _YEAR_HEADING.fullmatch(line)
        if not header or int(header.group(1)) != year:
            continue
        # Only contiguous annual result sentences directly under this heading.
        for row in lines[i + 1:]:
            if not row.strip():
                continue
            match = _ANNUAL_SENTENCE.match(row)
            if not match:
                break
            if (
                _amount(match.group(1)) == amount
                and quote.startswith(normalize_text(row[:match.end()]))
            ):
                return True
    return False


def _annual_table_support(lines, quote, year, amount):
    for i, line in enumerate(lines):
        header = _TABLE_HEADER.fullmatch(line)
        if not header:
            continue
        years = [int(y) for y in re.findall(r"20\d{2}", header.group(1))]
        if year not in years or len(set(years)) != len(years):
            continue
        for row in lines[i + 1:i + 31]:
            # Never borrow a header across a different period/table heading.
            if _PERIOD_BOUNDARY.search(row):
                break
            if not _DOLLAR_ROW.fullmatch(row):
                continue
            values = [_amount(v) for v in re.findall(_DOLLAR_NUMBER, row)]
            if (
                len(values) == len(years)
                and values[years.index(year)] == amount
                and quote.startswith(normalize_text(row))
            ):
                return True
    return False


def supported_fiscal_year(answer, missing, selected_evidence):
    """Return the missing year only when the selected quote's context ties
    the claimed amount to that annual period. Otherwise return None.

    selected_evidence contains already validated exact (quote, chunk) pairs.
    This does not provide semantic entailment or general table extraction.
    """
    matches = list(_FISCAL_YEAR.finditer(answer))
    if len(matches) != 1 or len(missing) != 1:
        return None
    match = matches[0]
    year = int(match.group(1))
    if missing[0] != str(year):
        return None
    # Removing the specific fiscal label (not all identical numbers) ensures
    # a monetary claim whose value happens to equal a year is still checked.
    rest = answer[:match.start()] + answer[match.end():]
    amounts = numbers_in_text(rest, answer=True)
    if len(amounts) != 1 or Decimal(year) in amounts:
        return None
    amount = next(iter(amounts))
    # The two supported context patterns are monetary, not percentages.
    dollar_values = [_amount(v) for v in re.findall(_DOLLAR_NUMBER, rest)]
    if dollar_values != [amount] or amount == 0:
        return None
    for quote, item in selected_evidence:
        if amount not in numbers_in_text(quote):
            continue
        lines = item["text"].splitlines()
        if _annual_sentence_support(lines, quote, year, amount):
            return str(year)
        if _annual_table_support(lines, quote, year, amount):
            return str(year)
    return None
