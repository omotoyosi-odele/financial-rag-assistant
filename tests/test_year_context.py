"""Regression tests for the narrowly scoped year-context recovery."""
import json
import unittest

from langchain_core.messages import ToolMessage
from src.verification import EvidenceSelection, validate_and_render

NARRATIVE = (
    "2025 Financial results review\n"
    "Reported net income for the year was $8,454 million, compared with $7,154 million in 2024.\n"
    "Adjusted net income for the year was $8,487 million, compared with $7,272 million in 2024.\n"
)
SENTENCE = NARRATIVE.splitlines()[1]
TABLE = (
    "Provision for credit losses\n"
    "$ millions, for the year ended October 31 2025 2024\n"
    "Canadian Personal and Business Banking $ 1,365 $ 1,169\n"
    "Total provision for credit losses $ 2,342 $ 2,001\n"
)
ROW = TABLE.splitlines()[-1]


def verify(answer, text, quote, report_year=2025):
    messages = [ToolMessage(name="search_annual_reports", tool_call_id="t",
        content=json.dumps([{"source": "report.pdf", "pdf_page": 1,
                             "report_year": report_year, "text": text}]))]
    selection = EvidenceSelection(references=[{"evidence_id": 1, "quote": quote}])
    return validate_and_render(answer, selection, messages)[0]


class YearContextTests(unittest.TestCase):
    def test_annual_heading_supports_current_year_amount(self):
        self.assertIsNotNone(verify("Reported net income in fiscal 2025 was $8,454 million.", NARRATIVE, SENTENCE))

    def test_prior_year_amount_not_assigned_to_current_year(self):
        self.assertIsNone(verify("Reported net income in fiscal 2025 was $7,154 million.", NARRATIVE, SENTENCE))

    def test_unquoted_amount_is_not_supported_by_other_rows(self):
        self.assertIsNone(verify("Reported net income in fiscal 2025 was $8,487 million.", NARRATIVE, SENTENCE))

    def test_annual_header_supports_correct_table_column(self):
        self.assertIsNotNone(verify("Provision for credit losses in fiscal 2025 was $2,342 million.", TABLE, ROW))

    def test_wrong_table_column_rejected(self):
        self.assertIsNone(verify("Provision for credit losses in fiscal 2025 was $2,001 million.", TABLE, ROW))

    def test_other_table_column_correct_year(self):
        self.assertIsNotNone(verify("Provision for credit losses in fiscal 2024 was $2,001 million.", TABLE, ROW))

    def test_quarterly_not_annual(self):
        text = TABLE.replace("for the year ended", "for the three months ended")
        self.assertIsNone(verify("Provision for credit losses in fiscal 2025 was $2,342 million.", text, ROW))

    def test_publication_year_is_not_fiscal_year_evidence(self):
        self.assertIsNone(verify("Reported net income in fiscal 2025 was $8,454 million.", SENTENCE, SENTENCE))

    def test_no_borrowed_header_across_period_boundary(self):
        text = TABLE.replace(ROW, "For the three months ended October 31\n" + ROW)
        self.assertIsNone(verify("Provision for credit losses in fiscal 2025 was $2,342 million.", text, ROW))

    def test_unknown_year_and_amount_same_number(self):
        self.assertIsNone(verify("Provision for credit losses in fiscal 2025 was $2,025 million.", TABLE, ROW))

    def test_invented_roe_from_unrelated_quote(self):
        self.assertIsNone(verify("ROE in fiscal 2025 was 99.9%.", NARRATIVE, SENTENCE))

    def test_monetary_context_does_not_support_percentage(self):
        self.assertIsNone(verify("ROE in fiscal 2025 was 8454%.", NARRATIVE, SENTENCE))

    def test_multiple_years_not_recovered_by_single_year_rule(self):
        self.assertIsNone(verify("In fiscal 2025 net income was $8,454 million and in fiscal 2023 it was $7,154 million.", NARRATIVE, SENTENCE))

    def test_short_non_exact_quote_still_fails(self):
        self.assertIsNone(verify("Reported net income in fiscal 2025 was $8,454 million.", NARRATIVE, "8"))

    def test_launch_date_not_inferred_from_report_year(self):
        line = "We launched a new card featuring a notch for visually impaired clients."
        self.assertIsNone(verify("The card launched in 2025 includes a notch for visually impaired clients.", line, line))


if __name__ == "__main__":
    unittest.main()
