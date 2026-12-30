import json
from pathlib import Path
from flashrank import Ranker
from langchain_core.tools import tool

from src.retrieval import (
    get_vector_store,
    search_reports,
    rerank_results,
    get_parent_pages,
    read_parent_page
)

from src.calculations import absolute_change, percentage_change
from src.financial_facts import compare_financial_facts


def format_evidence(doc):
    return {
        "source": Path(doc.metadata["source"]).name,
        "report_year": doc.metadata["report_year"],
        "pdf_page": doc.metadata["page"] + 1,
        "parent_id": doc.metadata["parent_id"],
        "text": doc.page_content
    }


def build_tools():
    store = get_vector_store()
    ranker = Ranker(model_name="ms-marco-MiniLM-L-12-v2")
    parent_pages = get_parent_pages()
    available_years = {page.metadata["report_year"] for page in parent_pages.values()}

    @tool
    def search_annual_reports(query: str, report_year: int | None = None) -> str:
        """Search annual reports for relevant evidence. The report year
        identifies the publication, not necessarily the year of a financial figure.
        """

        requested_year = report_year
        if report_year is not None and report_year not in available_years:
            if report_year > max(available_years):
                return "The requested reporting year is outside the available corpus."
            report_year = None

        candidates = search_reports(
            store, query, report_year=report_year, k=20
        )

        if not candidates:
            return "No relevant documents found."

        ranked = rerank_results(ranker, query, candidates)

        evidence = [
            format_evidence(candidates[result["id"]])
            for result in ranked
        ]

        if requested_year != report_year:
            for item in evidence:
                item["search_scope"] = (
                    f"Report year {requested_year} unavailable. "
                    "Searched all available annual reports instead."
                )

        return json.dumps(evidence, ensure_ascii=False)

    @tool
    def read_source_page(parent_id: str) -> str:
        """Read the complete source PDF page using a parent ID obtained
        from annual report search results.
        """

        if parent_id not in parent_pages:
            return "Source page not found."

        page = read_parent_page(parent_pages, parent_id)

        return json.dumps(format_evidence(page), ensure_ascii=False)

    @tool
    def compare_annual_financial_metrics(
        metric: str,
        old_year: int,
        new_year: int
    ) -> str:
        """Compare a supported consolidated annual financial metric
        between two fiscal years using the detailed financial highlights
        tables in CAD millions.

        Supports reported net income, revenue, net interest income,
        non-interest income, provision for credit losses,
        non-interest expenses, income before income taxes and income taxes.

        Returns source figures, absolute change, percentage change
        and precise source references. For an unsupported metric, use
        search_annual_reports instead.
        """

        try:
            result = compare_financial_facts(
                parent_pages.values(),
                metric,
                old_year,
                new_year
            )

            return json.dumps(result, ensure_ascii=False)

        except (ValueError, StopIteration) as error:
            return json.dumps({"error": str(error)})
    
    return [
        search_annual_reports,
        read_source_page,
        absolute_change,
        percentage_change,
        compare_annual_financial_metrics
    ]
