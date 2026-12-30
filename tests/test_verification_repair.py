"""Deterministic regression tests with mocked model outputs."""
import json
import unittest
from langchain_core.messages import ToolMessage
from src.verification import (
    EvidenceReference, EvidenceSelection, RepairedAnswer, verify_with_repair
)


TEXT = "2024 financial results: reported net income was $7,154 million."


class FakeModel:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = 0

    def with_structured_output(self, schema, method):
        return self

    def invoke(self, prompt):
        self.calls += 1
        return self.answers.pop(0)


def evidence():
    return [ToolMessage(
        name="search_annual_reports", tool_call_id="test",
        content=json.dumps([{"source": "cibc-annualreport-24.pdf",
                             "pdf_page": 22, "text": TEXT}])
    )]


def selection(quote=TEXT):
    return EvidenceSelection(references=[EvidenceReference(evidence_id=1, quote=quote)])


class RepairTests(unittest.TestCase):
    def test_already_valid_draft_is_not_rewritten(self):
        model = FakeModel(selection())
        answer, trace = verify_with_repair(
            model, "Net income?", "2024 net income was 7,154 million.",
            evidence(), repair_enabled=True
        )
        self.assertIn("PDF page 22", answer)
        self.assertEqual(model.calls, 1)
        self.assertEqual(trace["final_reason"], "accepted")

    def test_one_bounded_repair_recovers_supported_answer(self):
        model = FakeModel(selection(), RepairedAnswer(
            answer="Reported net income was $7,154 million.",
            references=selection().references
        ))
        answer, trace = verify_with_repair(
            model, "Net income?", "Net income was $9,999 million.",
            evidence(), repair_enabled=True
        )
        self.assertEqual(model.calls, 2)
        self.assertIn("7,154", answer)
        self.assertIn("unsupported_numbers", trace["attempts"][0]["reason"])
        self.assertEqual(trace["attempts"][1]["reason"], "accepted")

    def test_wrong_repair_remains_rejected(self):
        model = FakeModel(selection(), RepairedAnswer(
            answer="Net income was 9999 million.", references=selection().references
        ))
        answer, trace = verify_with_repair(
            model, "Net income?", "Net income was 8888 million.",
            evidence(), repair_enabled=True
        )
        self.assertIsNone(answer)
        self.assertEqual(model.calls, 2)
        self.assertIn("unsupported_numbers", trace["final_reason"])

    def test_short_quote_still_rejected(self):
        model = FakeModel(selection("2"), RepairedAnswer(
            answer="Net income was 7154 million.",
            references=selection("2").references
        ))
        answer, trace = verify_with_repair(
            model, "Net income?", "Net income was 7154 million.",
            evidence(), repair_enabled=True
        )
        self.assertIsNone(answer)
        self.assertIn("quote_too_short", trace["final_reason"])

    def test_repair_off_by_default(self):
        model = FakeModel(selection())
        answer, trace = verify_with_repair(
            model, "Net income?", "Net income was 9999 million.", evidence()
        )
        self.assertIsNone(answer)
        self.assertEqual(model.calls, 1)

    def test_no_evidence_cannot_trigger_repair(self):
        model = FakeModel()
        answer, trace = verify_with_repair(
            model, "Net income?", "Net income was 7154 million.",
            [], repair_enabled=True
        )
        self.assertIsNone(answer)
        self.assertEqual(model.calls, 0)
        self.assertEqual(trace["final_reason"], "no_retrieved_evidence")


if __name__ == "__main__":
    unittest.main()
