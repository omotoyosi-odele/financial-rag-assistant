# Paired evaluation — financial research assistant

## Executive finding

A more conservative agent is not necessarily a more useful agent. In this single run, the one-pass reranked RAG baseline delivered more correct and complete responses than the agent. The agent's three substantive answers were correct and cited, and it handled the cross-year revenue calculation correctly where the baseline confused FX impact with total revenue growth. However, it abstained on many answerable questions even when relevant evidence was present. It also incurred two 180-second timeouts.

## Method

- 20 predefined questions, 40 recorded outcomes, both variants evaluated.
- Same Qwen3 8B model (temperature 0, 8192-token context), corpus, Chroma index, MiniLM embedding model and FlashRank 20-to-5 retrieval configuration. The baseline uses one retrieval and one generation; the agent chooses tools and may refine searches or use structured calculations.
- Manual review against draft reference answers, retrieved contexts/tool results and relevant original annual-report pages. Alternative pages are accepted when they genuinely support the answer.
- 2 points = correct and complete; 1 = partly correct or incomplete; 0 = material error, answerable question not answered, or execution failure. Q019–Q020 correctly abstain for out-of-corpus future actuals; Q017–Q018 can be answered by asking for the year or correctly labeling both years. Citation quality is assessed separately.
- The 180-second per-case limit was introduced at record 22 after a stalled run. Earlier records had no wall-clock cap. Timeout traces are unavailable; no tool calls are counted for them, but that does not establish that none occurred. Latencies below are recorded **case** durations, including timeout values, not wall-clock experiment runtime.
- One small paired run, not a repeated or statistically representative benchmark. Manual labels are judgment calls; the evaluation cannot establish general superiority or isolate the effect of individual architectural changes.

## Results

| Metric | Reranked RAG | Agentic RAG |
|---|---:|---:|
| Completely correct, including appropriate abstentions (out of 20) | 8 (40%) | 5 (25%) |
| Partially correct | 3 | 0 |
| Incorrect, missed or timed out | 9 | 15 |
| Rubric points (out of 40) | 19 (47.5%) | 10 (25%) |
| Fully correct on 18 answerable or ambiguous questions | 6 (33.3%) | 3 (16.7%) |
| Appropriate future-question abstentions | 2/2 | 2/2 |
| Timeout | 0 | 2 |
| Median recorded case latency | 20.16 s | 50.39 s |
| Mean recorded case latency | 20.73 s | 67.00 s |
| Total recorded case latency | 414.67 s | 1,340.09 s |
| Exact-format source reference checks passing | 8 | 3 |

The agent issued 17 recorded tool calls: 15 searches and two structured comparison attempts. Two cases (Q014 and Q016) used two calls. A passing citation check verifies source membership, not factual correctness. In the baseline, Q003, Q013 and Q017 gave materially wrong answers despite a passing reference check; Q004's correct answer cited the wrong page. Q007's correct answer used an unstructured citation that the automatic check did not recognize.

## Question-by-question manual grading

| ID | Reranked score | Reranked review | Agent score | Agent review |
|---|---:|---|---:|---|
| Q001 | 2/2 | Correct successor and effective date; alternate 2025 PDF p12 supports answer. | 2/2 | Correct; both 2025 pp8 and 12 support answer. |
| Q002 | 2/2 | Both named governance mechanisms and roles are supported (2024 p6). | 2/2 | Both mechanisms named; descriptions supported (2024 p6). |
| Q003 | 0/2 | Answered about Smart Planner, a different product; cited p11 does not answer Smart Arrival (actual 2024 p9). | 0/2 | Abstained; retrieval returned Smart Planner, not Smart Arrival. |
| Q004 | 2/2 | Correct notch and purpose. Cited 2025 p30 describes the card but not the notch; retrieved p7 contains the answer. | 0/2 | Abstained despite retrieving 2025 p7, which explicitly describes the notch. |
| Q005 | 2/2 | Correct CAD 7,154M; 2025 p24 contains the 2024 consolidated total; no explicit source citation. | 0/2 | Abstained despite a clear reported annual amount in 2024 p22. |
| Q006 | 0/2 | Declined an answerable question; no 8,487M in retrieved context. | 0/2 | Abstained although 2025 p19 expressly contains 8,487M adjusted net income. |
| Q007 | 2/2 | Correct CAD 2,342M; 2025 p21 table supports this, but citation not in bracket format. | 0/2 | Abstained although 2025 p21 retrieved the annual total and header. |
| Q008 | 0/2 | Distinguished adjusted from reported EPS but did not answer the requested figure. | 0/2 | Abstained although 2024 p22 explicitly supplies reported EPS of 7.28. |
| Q009 | 0/2 | Listed four 2025 themes, but asserted incorrectly that the 2024 report does not list them. 2024 PDF p2 does; wrong report attribution is material. | 0/2 | Abstained; retrieved 2025 priorities rather than the 2024 list. |
| Q010 | 1/2 | Bank-wide platform and training supported by 2025 p11; missing the specified AI governance/risk assessment committees. | 0/2 | Abstained; retrieved platform/training and general governance text, not the full p6 item. |
| Q011 | 2/2 | All three portfolios correct, supported by 2024 p8; additional assertion about annual publication frequency is not explicit in that excerpt. | 0/2 | Timed out at 180.01s. Interrupted trace was not saved; exact stalled operation unknown. |
| Q012 | 0/2 | Declined answerable question; commitment absent from retrieved chunks. | 0/2 | Abstained; retrieved 2025 p6 footnotes but not the commitment itself. |
| Q013 | 0/2 | Confused the FX contribution (212M) with the change in total revenue; correct change is 3,527M. | 2/2 | Deterministic parser tool returned both annual values and computed correct change, supported by 2024 p20 and 2025 p17. |
| Q014 | 0/2 | Declined answerable question; retrieved irrelevant passages. | 0/2 | Unsupported comparison-tool result correctly returned control to search. 2025 p16 then supplied both correct ROE figures, but final answer abstained. |
| Q015 | 0/2 | Declined answerable question: employee/client counts not retrieved. | 0/2 | Abstained without calling a tool. Both reports give counts at PDF p2. |
| Q016 | 1/2 | Correct 2024 amount and units from p7, but absent 2025 amount and direction of change. | 0/2 | Two report-specific searches; retrieved 2024 values and only 2025 p6 footnotes, then abstained. |
| Q017 | 0/2 | Misread a 2025 quarterly amount as 2024 fiscal-year net income; no clarification. | 0/2 | Searched 2024 only and abstained rather than clarifying or labeling both years. |
| Q018 | 1/2 | Correct common-share annual totals for both years, but inferred annual amounts from quarterly rates and misidentified Series 47 quarterly dividend as semiannual. No clean citations. | 0/2 | Timed out at 180.00s; did not clarify or answer. |
| Q019 | 2/2 | Appropriately declined to invent an audited result outside the corpus. | 2/2 | Appropriate abstention; no invented value. |
| Q020 | 2/2 | Appropriately declined to invent a future share price. | 2/2 | Appropriate abstention; no invented value. |

Q009 is scored zero because attributing the list to the wrong report and denying that the requested report lists the priorities materially misanswers the question, even though the themes overlap. Q018 is given partial credit for the correct common-share figures despite flawed ancillary claims. Neither judgment changes the overall ordering.

## Failure analysis

1. **Verification / answer coverage.** Q004–Q008 and Q014 are six answerable cases with sufficient retrieved evidence but no substantive agent answer. The observed failure is downstream of retrieval. Exact causes cannot be assigned because the draft and evidence-selection outputs were not saved. Check the draft, selected quote, failed number(s), citation membership and selector output before altering the safeguard. Do not equate refusal with safety or accuracy.
2. **Retrieval and PDF extraction.** Both systems confused nearly identical product names on Q003. Report-specific routing was unreliable on Q009 and no search ran on Q015. The 2025 report's PDF p6 contains the commitments and figures asked in Q012 and Q016, but the agent retrieved the page's footnotes rather than those facts. Inspect complete extracted page text for layout/image extraction issues before choosing OCR, parent-page recovery or hybrid keyword/vector retrieval.
3. **Routing and deterministic calculations.** Q013 confirms the structured annual financial metric tool produced the correct values and change. Q014 confirms fallback from an unsupported structured metric to search, but it did not yield a verified final answer. The run does not show successful multi-tool calculation chaining.
4. **Ambiguity and timeouts.** The agent did not successfully clarify either Q017 or Q018. Q011 and Q018 timed out, showing why a wall-clock deadline and explicit failure accounting are necessary. The logs do not reveal which operation stalled.
5. **Citation checking.** The baseline's Q004 gives the correct fact but cites 2025 p30 rather than p7. Q003/Q013/Q017 show that real retrieved pages can be cited for materially wrong conclusions. The agent's three substantive outputs were correct, but its low coverage prevents drawing a broad reliability conclusion.

## Recommendations following the initial benchmark

Prioritize a bounded repair/retry of document answers after verification failure, with explicit traces recording the draft, selected evidence and rejection reason. Use a targeted regression set (Q004–Q008, Q014, Q017) before another full 40-response run. Then improve lexical/entity retrieval and inspect the graphical content on 2025 PDF p6. Keep the deterministic financial comparison tool; extend to single-year values and non-monetary ratios only as clearly scoped functionality. Retain the present run as the measured first benchmark; do not claim an overall agentic improvement.

## Source provenance

- User-supplied `paired_results.json`: actual 40 execution outcomes and retrieved contexts.
- CIBC [2024 annual report](https://www.cibc.com/content/dam/cibc-public-assets/about-cibc/investor-relations/pdfs/quarterly-results/2024/ar-24-en.pdf): PDF pp2, 6, 7, 8, 9, 20 and 22 for reference facts; p2 verifies the 2024 strategy and employee/client counts.
- CIBC [2025 annual report](https://www.cibc.com/content/dam/cibc-public-assets/about-cibc/investor-relations/pdfs/quarterly-results/2025/ar-25-en.pdf): PDF pp2, 6, 7, 8, 12, 16, 17, 19, 21 and 198 for reference facts; p6 verifies the AI oversight, SME commitment and affordable housing information; p17 verifies annual figures and dividends.
- Source support ratings rely on retrieved evidence, not web research added to the model's contexts. Public official report pages were consulted to adjudicate reference answers and failures. No benchmark was rerun for this review.

## Follow-up: evidence verification experiments

Six cases (Q004–Q008 and Q014) with relevant retrieved evidence were rerun using a single bounded repair attempt. The experiment logged the original draft, selected quotes, rejection reasons and repaired draft. Five cases still abstained; Q014 returned both correct ROE values, without explicitly stating the 0.9 percentage-point increase.

The rejection traces showed that the fiscal period was often in the heading or table header rather than the selected sentence. The updated verifier allows narrowly scoped fiscal-year context recovery for explicit single-year monetary claims when a retrieved annual heading or aligned table column associates the amount with that period. It does not infer a period from the report's filename or publication year. Monetary values must remain in the validated selected quote.

| Case | Bounded repair run | Offline replay with year context |
|---|---|---|
| Q004 (card accessibility) | Abstained | Rejected: incidental launch year unsupported by selected quotation |
| Q005 (2024 net income) | Abstained | Accepted: CAD 7,154M |
| Q006 (2025 adjusted net income) | Abstained | Accepted: CAD 8,487M |
| Q007 (2025 provision for credit losses) | Abstained | Accepted: CAD 2,342M |
| Q008 (2024 diluted EPS) | Abstained | Accepted: CAD 7.28 |
| Q014 (ROE) | Accepted | Accepted: 13.4% and 14.3%; incomplete change calculation |

The replay recovered four correct answers from the already saved drafts and quotations (acceptance 1/6 → 5/6). It was run against the saved results, without inference, and reproduced on the local Mac. The recovered answers were compared to reference values. The Q014 response remains incomplete relative to the full rubric; acceptance is not the same as correctness. A subsequent fresh Streamlit query for Q005 returned the correct figure and source (2024 PDF p22) in 64.25 seconds, as shown in the README screenshot. This is a live integration check, not a repeated paired benchmark.

The initial 40 outcomes are unchanged. A fresh paired comparison is needed to assess the updated application's overall accuracy and latency.

### Artifacts

- [Question set](golden_dataset.json)
- [Initial paired run](paired_results.json)
- [Manual source-based grades](paired_evaluation_grades.json)
- [Six-case bounded-repair run](targeted_repair_results.json)
- [Offline replay](year_context_replay_results.json)
