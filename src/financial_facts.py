import re
from pathlib import Path
from src.ingest_agentic import load_pages
from src.calculations import absolute_change, percentage_change


METRIC_ROWS = {
    "reported net income": "Net income",
    "net income": "Net income",
    "total revenue": "Total revenue",
    "revenue": "Total revenue",
    "net interest income": "Net interest income",
    "non-interest income": "Non-interest income",
    "provision for credit losses": "Provision for credit losses",
    "non-interest expenses": "Non-interest expenses",
    "income before income taxes": "Income before income taxes",
    "income taxes": "Income taxes"
}


def find_financial_highlights(pages, report_year):
    matches = [
        page for page in pages
        if page.metadata["report_year"] == report_year
        and "financial highlights" in page.page_content.lower()
        and "financial results ($ millions)" in page.page_content.lower()
    ]

    if len(matches) != 1:
        raise ValueError("Could not identify a unique financial highlights table.")

    return matches[0]


def get_financial_fact(pages, metric, fiscal_year):
    label = METRIC_ROWS.get(metric.lower().strip())

    if label is None:
        raise ValueError(f"Unsupported financial metric: {metric}")

    page = find_financial_highlights(pages, fiscal_year)

    lines = page.page_content.splitlines()

    header = next(
        line for line in lines
        if "As at or for the year ended October 31" in line
    )

    years = [
        int(year) for year in re.findall(r"\b20\d{2}\b", header)
    ]

    for line in lines:
        match = re.fullmatch(
            rf"{re.escape(label)}\s+([\d,$()\s-]+)",
            line.strip(),
            re.IGNORECASE
        )

        if match:
            values = re.findall(
                r"\(?-?\d+(?:,\d{3})*\)?",
                match.group(1)
            )

            if len(values) != len(years):
                raise ValueError("Financial table columns do not align.")

            amounts = [
                int(value.replace(",", "").replace("(", "-").replace(")", ""))
                for value in values
            ]

            return {
                "metric": metric,
                "fiscal_year": fiscal_year,
                "amount": amounts[years.index(fiscal_year)],
                "unit": "CAD millions",
                "source": Path(page.metadata["source"]).name,
                "pdf_page": page.metadata["page"] + 1,
                "header": header.strip(),
                "row": line.strip()
            }

    raise ValueError("Financial metric not found in table.")


def compare_financial_facts(pages, metric, old_year, new_year):
    old = get_financial_fact(pages, metric, old_year)
    new = get_financial_fact(pages, metric, new_year)

    inputs = {
        "old_value": old["amount"],
        "new_value": new["amount"]
    }

    return {
        "old": old,
        "new": new,
        "absolute_change": absolute_change.invoke(inputs),
        "percentage_change": percentage_change.invoke(inputs)
    }


if __name__ == "__main__":
    pages = load_pages()

    result = compare_financial_facts(
        pages, "reported net income", 2024, 2025
    )

    print(result)
