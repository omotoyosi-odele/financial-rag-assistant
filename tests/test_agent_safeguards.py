import json
import unittest
from decimal import Decimal
from types import SimpleNamespace

from src.agent_policy import comparison_results_succeeded
from src.evidence_checks import valid_quote, numbers_supported


def message(name="compare_annual_financial_metrics", content=None, status="success"):
    if content is None:
        content = json.dumps({
            "old": {}, "new": {}, "absolute_change": 1, "percentage_change": 1
        })
    return SimpleNamespace(name=name, content=content, status=status)


class RoutingTests(unittest.TestCase):
    def test_successful_comparison(self):
        self.assertTrue(comparison_results_succeeded([message()]))

    def test_unsupported_metric_returns_to_agent(self):
        self.assertFalse(comparison_results_succeeded([
            message(content='{"error":"Unsupported financial metric"}')
        ]))

    def test_missing_year_tool_error_returns_to_agent(self):
        self.assertFalse(comparison_results_succeeded([
            message(status="error", content="Error: missing required year")
        ]))

    def test_malformed_json_and_empty_batch(self):
        self.assertFalse(comparison_results_succeeded([message(content="not JSON")]))
        self.assertFalse(comparison_results_succeeded([]))

    def test_mixed_batch_returns_to_agent(self):
        self.assertFalse(comparison_results_succeeded([
            message(), message(name="search_annual_reports")
        ]))


class EvidenceTests(unittest.TestCase):
    def test_one_letter_quote_rejected(self):
        self.assertFalse(valid_quote("R", "Reported net income was $7,154 million."))

    def test_exact_quote_normalizes_whitespace(self):
        self.assertTrue(valid_quote(
            "Reported net income was $7,154 million.",
            "Reported net income was\n $7,154 million."
        ))

    def test_unrelated_quote_does_not_support_invented_roe(self):
        self.assertFalse(numbers_supported(
            "ROE was 99.9%",
            ["Reported net income for 2024 was $7,154 million."]
        ))

    def test_numbers_and_years_match(self):
        self.assertTrue(numbers_supported(
            "2024 reported net income was 7154 million.",
            ["2024 reported net income was $7,154 million."]
        ))

    def test_missing_year_rejected(self):
        self.assertFalse(numbers_supported(
            "2025 reported net income was 7154 million.",
            ["2024 reported net income was $7,154 million."]
        ))

    def test_calculator_result_with_supported_operands(self):
        quotes = ["Reported return on common shareholders' equity was 13.4% and 14.3%."]
        calculated = [{
            "old_value": Decimal("13.4"),
            "new_value": Decimal("14.3"),
            "result": Decimal("0.9000000000000004")
        }]
        self.assertTrue(numbers_supported(
            "ROE changed from 13.4% to 14.3%, up 0.9 percentage points.",
            quotes, calculated
        ))
        self.assertFalse(numbers_supported(
            "ROE increased by 0.9 percentage points.",
            ["Reported return on common shareholders' equity was 14.3%."],
            calculated
        ))

    def test_incorrect_signed_amount_rejected(self):
        self.assertFalse(numbers_supported(
            "Net change: -14.3", ["Reported net change: +14.3 million."]
        ))


if __name__ == "__main__":
    unittest.main()
