"""Small, deterministic policies shared by the graph and its tests."""

import json

CLARIFICATION_TOKEN = "CLARIFY_FISCAL_YEAR"
CLARIFICATION_ANSWER = (
    "Which fiscal year would you like me to research? "
    "Please restate your question with the year."
)
ABSTENTION = "Unable to produce a verified, cited answer."


def comparison_results_succeeded(results):
    """Render directly only when the entire latest tool batch succeeded."""
    if not results:
        return False

    for message in results:
        if (
            message.name != "compare_annual_financial_metrics"
            or getattr(message, "status", None) == "error"
        ):
            return False
        try:
            result = json.loads(message.content)
        except (TypeError, json.JSONDecodeError):
            return False
        if not isinstance(result, dict) or "error" in result:
            return False
        if not {"old", "new", "absolute_change", "percentage_change"} <= result.keys():
            return False

    return True
