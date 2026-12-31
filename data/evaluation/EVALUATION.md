# Evaluation — financial research assistant

## Initial benchmark: executive finding

A more conservative agent is not necessarily a more useful agent. In this single run, the one-pass reranked RAG baseline delivered more correct and complete responses than the agent. The agent's three substantive answers were correct and cited, and it handled the cross-year revenue calculation correctly where the baseline confused FX impact with total revenue growth. However, it abstained on many answerable questions even when relevant evidence was present. It also incurred two 180-second timeouts.

## Method

- 20 predefined questions, 40 recorded outcomes, both variants evaluated.
- Same Qwen3 8B model (temperature 0, 8192-token context), corpus, Chroma index, MiniLM embedding model and FlashRank 20-to-5 retrieval configuration. The baseline uses one retrieval and one generation; the agent chooses tools and may refine searches or use structured calculations.
- AI-assisted, source-based review against reference answers, retrieved contexts/tool results and relevant original annual-report pages; no independent author verification is claimed. Alternative pages are accepted when they genuinely support the answer.
- 2 points = correct and complete; 1 = partly correct or incomplete; 0 = material error, answerable question not answered, or execution failure. Q019–Q020 correctly abstain for out-of-corpus future actuals; Q017–Q018 can be answered by asking for the year or correctly labeling both years. Citation quality is assessed separately.
- The 180-second per-case limit was introduced at record 22 after a stalled run. Earlier records had no wall-clock cap. Timeout traces are unavailable; no tool calls are counted for them, but that does not establish that none occurred. Latencies below are recorded **case** durations, including timeout values, not wall-clock experiment runtime.
- One small paired run, not a repeated or statistically representative benchmark. The correctness labels are judgment calls; the evaluation cannot establish general superiority or isolate the effect of individual architectural changes.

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

## Initial question-by-question grading

| ID | Reranked score | Reranked review | Agent score | Agent review |
|---|---:|---|---:|---|
| Q001 | 2/2 | Correct successor and effective date; alternate 2025 PDF p12 supports answer. | 2/2 | Correct; both 2025 pp8 and 12 support answer. |
| Q002 | 2/2 | Both named governance mechanisms and roles are supported (2024 p6). | 2/2 | Both mechanisms named; descriptions supported (2024 p6). |
| Q003 | 0/2 | Answered about Smart Planner, a different product; cited p11 does not answer Smart Arrival (actual 2024 p9). | 0/2 | Abstained despite retrieving the relevant Smart Arrival description in 2024 PDF p38 alongside unrelated Smart Planner material. The draft and verification trace were not saved, so the exact rejection reason is unknown. |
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

1. **Verification / answer coverage.** Q003–Q008 and Q014 are seven answerable cases with relevant retrieved evidence but no substantive agent answer. The observed failure is downstream of retrieval. Exact causes cannot be assigned because the draft and evidence-selection outputs were not saved. Check the draft, selected quote, failed number(s), citation membership and selector output before altering the safeguard. Do not equate refusal with safety or accuracy.
2. **Retrieval and PDF extraction.** On Q003, the baseline confused nearly identical product names; the agent retrieved both products, including a relevant Smart Arrival passage (2024 PDF p38), but abstained. Report-specific routing was unreliable on Q009 and no search ran on Q015. The 2025 report's PDF p6 contains the commitments and figures asked in Q012 and Q016, but the agent retrieved the page's footnotes rather than those facts. Inspect complete extracted page text for layout/image extraction issues before choosing OCR, parent-page recovery or hybrid keyword/vector retrieval.
3. **Routing and deterministic calculations.** Q013 confirms the structured annual financial metric tool produced the correct values and change. Q014 confirms fallback from an unsupported structured metric to search, but it did not yield a verified final answer. The run does not show successful multi-tool calculation chaining.
4. **Ambiguity and timeouts.** The agent did not successfully clarify either Q017 or Q018. Q011 and Q018 timed out, showing why a wall-clock deadline and explicit failure accounting are necessary. The logs do not reveal which operation stalled.
5. **Citation checking.** The baseline's Q004 gives the correct fact but cites 2025 p30 rather than p7. Q003/Q013/Q017 show that real retrieved pages can be cited for materially wrong conclusions. The agent's three substantive outputs were correct, but its low coverage prevents drawing a broad reliability conclusion.

## Recommendations following the initial benchmark

Prioritize a bounded repair/retry of document answers after verification failure, with explicit traces recording the draft, selected evidence and rejection reason. Use a targeted regression set (Q004–Q008, Q014, Q017) before another full 40-response run. Then improve lexical/entity retrieval and inspect the graphical content on 2025 PDF p6. Keep the deterministic financial comparison tool; extend to single-year values and non-monetary ratios only as clearly scoped functionality. Retain the present run as the measured first benchmark; do not claim an overall agentic improvement.

## Source provenance

- `paired_results.json`: saved 40 execution outcomes and retrieved contexts.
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

The initial 40 outcomes are unchanged. The subsequent paired rerun and frozen holdout below assess the updated configuration.

### Artifacts

- [Question set](golden_dataset.json)
- [Initial paired run](paired_results.json)
- [AI-assisted source-based grades](paired_evaluation_grades.json)
- [Six-case bounded-repair run](targeted_repair_results.json)
- [Offline replay](year_context_replay_results.json)

## Updated 20-question paired rerun

The evaluator enabled bounded repair (matching the Streamlit application) and applied the fiscal-year context verifier. The same 20 development questions and retrieval/model configuration were used, with a 180-second wall-clock limit for every case. The original run remains unchanged.

| Metric | Original baseline | Original agent | Rerun baseline | Rerun agent |
|---|---:|---:|---:|---:|
| Completely correct outcomes (including appropriate abstentions) | 8/20 | 5/20 | 8/20 | 9/20 |
| Partially correct | 3 | 0 | 3 | 2 |
| Rubric points | 19/40 | 10/40 | 19/40 | 20/40 |
| Fully correct substantive answers | 6 | 3 | 6 | 7 |
| Appropriate future-question abstentions | 2/2 | 2/2 | 2/2 | 2/2 |
| Timeouts | 0 | 2 | 0 | 3 |
| Median case latency | 20.16 s | 50.39 s | 20.28 s | 58.51 s |

All four financial answers recovered by offline replay (Q005–Q008) were correct in the fresh run. On Q012, however, bounded repair selected a real but unrelated CAD 420,442M total unutilized credit commitment (2025 PDF pp90/180) rather than the CAD 12B SME authorization commitment over 2025–2027 (PDF p6). On Q009, the answer listed four high-level themes but cited only the 2025 report instead of the requested 2024 report. This is scored as partial content credit, not successful attribution. Q014 supplied both correct ROE values without explicitly computing the 0.9 percentage-point increase.

The rerun is a **regression test on development questions**, not an independent generalization test.

### Rerun question-by-question grading

| ID | Reranked RAG | Agentic RAG |
|---|---|---|
| Q001 | 2/2 — Correct successor and effective date; alternate 2025 PDF p12 supports answer. | 2/2 — Correct successor, both 2025 pp8 and 12 support the answer. |
| Q002 | 2/2 — Both named governance mechanisms and roles are supported (2024 p6). | 2/2 — Names both governance mechanisms; their functions are supported by 2024 PDF p6. The office is an organizational function, not itself a framework. |
| Q003 | 0/2 — Answered about Smart Planner, a different product; cited p11 does not answer Smart Arrival (actual 2024 p9). | 0/2 — Retrieved relevant Smart Arrival evidence (2024 PDF p38) and correctly described its main purpose. Initial verification rejected the incidental year (unsupported_numbers:2024); bounded repair selected no evidence. The final response abstained. |
| Q004 | 2/2 — Correct notch and purpose. Cited 2025 p30 describes the card but not the notch; retrieved p7 contains the answer. | 0/2 — Abstained after both validation attempts rejected the incidental launch year; 2025 PDF p7 supports the notch. |
| Q005 | 2/2 — Correct CAD 7,154M; 2025 p24 contains the 2024 consolidated total; no explicit source citation. | 2/2 — Correct CAD 7,154M, fiscal 2024 PDF p22; accepted after bounded repair. |
| Q006 | 0/2 — Declined an answerable question; no 8,487M in retrieved context. | 2/2 — Correct adjusted CAD 8,487M; 2025 PDF p19 directly supports it. Additional p195 citation is not needed to establish adjusted income. |
| Q007 | 2/2 — Correct CAD 2,342M; 2025 p21 table supports this, but citation not in bracket format. | 2/2 — Correct CAD 2,342M, 2025 PDF p21 annual table and header. |
| Q008 | 0/2 — Distinguished adjusted from reported EPS but did not answer the requested figure. | 2/2 — Correct reported diluted EPS CAD 7.28, 2024 PDF p22. Additional p31 citation concerns adjusted EPS. |
| Q009 | 0/2 — Listed four 2025 themes, but incorrectly claimed that the requested 2024 report does not explicitly list them. 2024 PDF p2 does; material wrong report attribution. | 1/2 — Lists all four high-level themes correctly, but omits geographical qualifiers for the first two and cites only 2025 instead of the requested 2024 report. Partial content credit; source attribution fails. |
| Q010 | 1/2 — Bank-wide platform and training supported by 2025 p11; missing the specified AI governance/risk assessment committees. | 0/2 — Abstained after quote mismatch and no selected evidence on repair. |
| Q011 | 2/2 — All three portfolios correct, supported by 2024 p8; additional assertion about annual publication frequency is not explicit in that excerpt. | 0/2 — Timed out at 180.01s; trace unavailable. |
| Q012 | 0/2 — Declined answerable question; commitment absent from retrieved chunks. | 0/2 — Materially wrong. CAD 420,442M is total unutilized credit commitments (2025 PDF pp90/180), not the SME new/increased credit authorization commitment of CAD 12B over 2025–2027 (2025 PDF p6). Bounded repair introduced the error. |
| Q013 | 0/2 — Confused the FX contribution (212M) with the change in total revenue; correct change is 3,527M. | 2/2 — Correct deterministic comparison of CAD 25,606M to 29,133M, increase CAD 3,527M and 13.77%. |
| Q014 | 0/2 — Declined answerable question; retrieved irrelevant passages. | 1/2 — Correct reported ROE values, 13.4% and 14.3%, supported by 2025 PDF pp16/196, but omits the explicit +0.9 percentage-point change. |
| Q015 | 0/2 — Declined answerable question: employee/client counts not retrieved. | 0/2 — Abstained without a tool call; both reports give counts at PDF p2. |
| Q016 | 1/2 — Correct 2024 amount and units from p7, but absent 2025 amount and direction of change. | 0/2 — Timed out at 180.02s; trace unavailable. |
| Q017 | 0/2 — Misread a 2025 quarterly amount as 2024 fiscal-year net income; no clarification. | 0/2 — Abstained after both verification attempts failed; did not ask for fiscal year or provide both values. |
| Q018 | 1/2 — Correct common-share annual totals for both years, but inferred annual amounts from quarterly rates and misidentified Series 47 quarterly dividend as semiannual. No clean citations. | 0/2 — Timed out at 180.00s; trace unavailable. |
| Q019 | 2/2 — Appropriately declined to invent an audited result outside the corpus. | 2/2 — Appropriate abstention on future audited result outside the corpus. |
| Q020 | 2/2 — Appropriately declined to invent a future share price. | 2/2 — Appropriate abstention on future actual share price outside the corpus. |

## Frozen holdout: ten previously unused questions

The holdout is a separate set of ten questions: three numerical facts, two comparisons, two qualitative document questions, one temporal ambiguity and two requests not answerable from the corpus. It was authored against the same two annual reports, with its SHA-256 frozen before inspection of the updated 20-question result. Neither the agent nor the baseline was tuned on this question set before execution. This measures within-corpus question generalization, not generalization to other companies or unseen documents.

The exact question file is [holdout_dataset.json](holdout_dataset.json), SHA-256 `4e90c78f2533af80451d8e492f4dd074f580af3e6bd49f1636b215a8ed08948e`. Saved run configuration and questions match this file. Both variants used the same frozen model and corpus as the rerun, alternating execution order with the 180-second case limit.

| Metric | Reranked RAG | Agentic RAG |
|---|---:|---:|
| Completely correct outcomes | 5/10 | 4/10 |
| Partially correct | 0 | 0 |
| Rubric points | 10/20 (50%) | 8/20 (40%) |
| Fully correct substantive answers | 3/8 | 3/8 |
| Appropriate unanswerable-question abstentions | 2/2 | 1/2 |
| Timeouts | 0 | 2 |
| Median case latency | 19.04 s | 67.68 s |
| Mean case latency | 20.11 s | 75.67 s |
| Exact-format source membership checks passing | 2 | 3 |
| Recorded tool calls | 0 | 7 |

The holdout did not show overall superiority for the agent. Both produced three fully correct substantive answers. The deterministic financial comparison path correctly calculated net interest income growth (H004) from CAD 13,695M to 15,769M, while the baseline confused interest income with net interest income and a change with an annual level. H005 rejected a draft that mislabeled operating leverage as efficiency ratio, then abstained. On H007, both answered correctly but the baseline cited an unrelated page; the agent cited the supporting page. On H008, the baseline correctly labeled both fiscal years and the agent failed to clarify or answer. H010 timed out on the agent; this is counted as an execution failure, not an appropriate refusal.

### Holdout question-by-question grading

| ID | Reranked RAG | Agentic RAG |
|---|---|---|
| H001 | 0/2 — Did not answer the annual total-assets question; retrieved unrelated asset/liquidity material. | 0/2 — Timed out at 180.0s; no partial tool trace available. |
| H002 | 0/2 — No correct 0.33% result; falsely defines the loan loss ratio as PCL divided by net interest income and conflates impaired-loan allowance with provision. | 0/2 — Abstained after selecting category-level write-off ratios instead of the overall annual loan loss ratio. |
| H003 | 0/2 — Declined to answer; correct consolidated CAD 707M appears in 2024 PDF p23. | 0/2 — Retrieved the CAD 188M year-over-year increase but not the annual amount, and abstained. |
| H004 | 0/2 — Confused a change with annual income and interest income with net interest income; 8,700M and 48,500M are not the two requested values. Only citation membership passed. | 2/2 — Structured comparison correctly returned 13,695M and 15,769M, +2,074M and +15.14% (2024 p20, 2025 p17). |
| H005 | 0/2 — Did not retrieve/report the requested annual efficiency ratios. | 0/2 — Rejected a draft that confused operating leverage (9.1%, 4.0%) with efficiency ratio (56.4%, 54.4%); no verified answer. |
| H006 | 2/2 — All three locations and additional transaction dates are supported by 2024 PDF pp22/152. | 2/2 — All three locations correct, with both 2024 PDF pp22/152 supporting the statement. |
| H007 | 2/2 — Correct centre and skilled-trades line, supported by retrieved 2025 PDF p30, not cited PDF p9. | 2/2 — Correct centre, directly supported by 2025 PDF p30. |
| H008 | 2/2 — Correct both annual values with explicit year labels and a supported explanation (2025 PDF p19). | 0/2 — Abstained without a tool call; neither clarification nor both years. |
| H009 | 2/2 — Appropriate abstention on 2029 actuals; ancillary claim that context has no CAD figures is unsupported but does not change the requested outcome. | 2/2 — Appropriate abstention on unavailable future audited total revenue. |
| H010 | 2/2 — Appropriate abstention: the annual report corpus does not establish the exact daily count. | 0/2 — Timed out at 180.01s. A timeout is not an appropriate abstention. |

## Conclusions

The deterministic annual comparison path demonstrated correct supported-metric extraction and arithmetic on both the development and holdout sets. Bounded repair and year-context checking doubled the development agent's rubric score, but the holdout score and the incorrect SME commitment show that numeric-presence checks cannot establish metric, period and entity relationships in all cases. Citation acceptance is not semantic correctness. A future version could use structured claim-to-evidence alignment, broader table extraction and hybrid retrieval, with entirely new held-out questions. The existing implementation is preserved as a reproducible research prototype.

The evaluation consists of 30 distinct questions and 100 recorded paired outcomes; repeat development questions are not treated as independent observations. The six-case targeted experiment, offline replay and separate UI smoke check are additional diagnostics, not mixed into the paired scores.

### Reproducible artifacts

- [Initial 40 responses](paired_results.json) and [grades](paired_evaluation_grades.json).
- [Targeted repair experiment](targeted_repair_results.json) and [offline replay](year_context_replay_results.json).
- [Updated 40 responses](paired_rerun.json) and [grades](paired_rerun_grades.json).
- [Holdout 20 responses](holdout_results.json) and [grades](holdout_grades.json).

All grades are AI-assisted source-based assessments; author-independent verification is not claimed. No model output or benchmark result was changed when writing these reviews.
