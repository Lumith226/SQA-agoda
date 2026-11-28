"""Shared, explicit scope and report text. Counts are always supplied by run artefacts."""
from urllib.parse import quote
BRANCH="final-revision-20261128"
REPOSITORY="https://github.com/Lumith226/SQA-agoda"
PROJECT_URL=f"{REPOSITORY}/tree/{BRANCH}/ReSQA-main"
UNIT_URL=f"{PROJECT_URL}/agoda-be/tests/unit"
SYSTEM_URL=f"{PROJECT_URL}/agoda-be/tests/system"
API_URL=f"{PROJECT_URL}/api-tests"
THESIS_URL=f"{REPOSITORY}/blob/{BRANCH}/ReSQA-main/"+quote("Đồ án tốt nghiệp.pdf")
PROMPTS_URL=f"{REPOSITORY}/blob/{BRANCH}/ReSQA-main/PROMPTS_USED.md"
DATE="28 November 2026"
TEAM="Do Dang An, Luu Minh Thang, Nguyen Trung Nguyen — Group 4"
LLM="Historical assistance reported in the supplied files: Claude and Gemini/Antigravity (exact historical model versions not independently verified). Final revision: ChatGPT/Codex. All final counts come from execution artefacts; no LLM prediction is an execution result."
SCOPE="System: Hotels, Bookings, Reviews_Promos and Authentication. Unit/component and API: Hotels, Rooms, Bookings, Promotions and Reviews. Payment/Stripe, live mail, external AI accuracy, flight booking, car booking and activity booking are outside this execution scope. Promotion-type rendering is not a test of those booking flows."
BASIS="Requirements in the supplied thesis are supplemented by explicitly labelled group acceptance criteria and observable interface contracts. Source code identifies the target and current interface, not automatically the correct business result. The group does not claim the thesis specifies a universal 500-character backend limit, an all-Vietnamese admin menu, or one common average/weighted rating."
COVERAGE_SCOPE="Statement coverage of models.py, serializers.py and views.py in hotels, rooms, bookings, promotions and reviews. Declarative migrations, URLs, app registration and constants are outside this metric. No branch/path coverage or 100% business correctness is claimed."
ENVIRONMENT="Local Django 4.2.21, SQLite migrated and seeded using the supplied seed command, React client/admin and Chrome via Playwright. USE_AI=False uses the source's neutral fallback, not real sentiment classification. Email uses Django memory backend; Stripe is not configured or executed."

RULES=[
 ("BR-GUI-01","Prices must be readable; the promotion-card whole-VND criterion is explicit for this test set.","Group display criterion; Appendix D; SYS-RVP-01"),
 ("BR-GUI-02","The tested promotion page must fit the 390x844 viewport without horizontal overflow.","Group viewport criterion; Appendix D; SYS-RVP-03"),
 ("BR-REV-01","Only authenticated customers may create reviews; the saved author is the authenticated user.","Thesis feature description + authenticated review flow; UT-REV-03/04; API-REV-02/03"),
 ("BR-REV-02","The selected rating contract is an integer from 1 through 5. Test values 0 and 6 must be rejected by the backend.","Group validation criterion aligned with the 1–5 UI; UT-REV-05/06; API-REV-04/05"),
 ("BR-REV-03","A submitted review needs a nonblank comment. Whitespace alone is invalid.","Group validation criterion aligned with the explicit FE validation; UT-REV-07/08; API-REV-06/07"),
 ("BR-REV-04","The visible FE comment control accepts at most 500 characters. The 499/500/501 tests use A characters to avoid Unicode counting or trim ambiguity.","Observable UI control contract, not an asserted thesis-wide API limit; SYS-RVP-14/42/43"),
 ("BR-REV-05","A user can edit or delete their own review; another user must not mutate it.","Ownership acceptance rule; UT-REV-09/10/11/12; API-REV-08/09/10/11; SYS-RVP-37/40/45/46"),
 ("BR-REV-06","Review creation, update and deletion must leave hotel review_count and avg_star consistent with its remaining review rows; no reviews means count=0 and average=0.","Selected statistics rule; UT-REV-03/09/11; API-REV-02/10; SYS-RVP-26/27/46"),
 ("BR-REV-07","Unicode must survive storage/display. Script markup may be stored as literal text; the tested FE must not execute it.","Text contract and Appendix F sample; UT-REV-13/14; API-REV-12/13; SYS-RVP-15/16"),
 ("BR-PRM-01","A management request requires authentication. Admin-labelled tests use an actual Admin JWT.","Group management-access criterion; UT-PRM-59; API-PRM-09; negative update/delete/link tests"),
 ("BR-PRM-02","A campaign's start date must precede its end date. Active selection also requires is_active and start<=now<=end.","Selected date/eligibility rule; UT-PRM-04/24/40/55/56; API-PRM-05/32/39; SYS-RVP-22/23/33/34/47/48"),
 ("BR-PRM-03","The tested percentage range is 0..100 inclusive; negative percentage/amount is invalid. Zero is permitted for a fixed-amount-only or no-discount record in this test contract.","Explicit group criterion resolving the previous 0<x inconsistency; UT-PRM-05/20/21/22/23/47; API-PRM-06/28/29/30/31"),
 ("BR-PRM-04","For the tested examples, percent discount is price*percent/100; a positive amount caps that percentage when both are provided. An amount-only campaign subtracts its fixed amount.","Selected calculation examples; UT-PRM-10/46/48/50; SYS-RVP-22/32. Oversized fixed-amount behaviour is not established by these examples."),
 ("BR-PRM-05","A room-level nonzero override takes precedence; zero uses the header value under the current serialization contract.","Interface contract; UT-PRM-25/30/51/52/53/54"),
 ("BR-PRM-06","A valid campaign cannot discount an unlinked room. Hotel counts are distinct hotel IDs, not room counts.","Association rule; SYS-RVP-24/49; SQL CheckDB"),
 ("BR-PRM-07","An inactive or expired campaign page must not advertise an active discounted offer under the selected acceptance criterion.","Group promotion-availability criterion; SYS-RVP-33/34"),
 ("BR-PRM-08","A promoted hotel's search card should identify its active offer under this group's content criterion.","Explicit group UI criterion; SYS-RVP-36; no claim of an incorrect charged amount from this case alone"),
 ("BR-TEST-01","Rejected writes must not leave unintended rows; an update retains the existing ID; each test restores the complete BEFORE data state.","Assignment CheckDB and Rollback requirements; native rollback audits"),
 ("BR-TEST-02","The local promotion list must render within 5 seconds under the recorded conditions; a single local observation does not establish production load performance.","Group NFR threshold; SYS-RVP-41"),
 ("BR-OTHER-01","Hotel, room and booking tests retain their submitted per-case inputs and expected contracts. Their detailed results remain in their own sheets.","Supplied tests; do not infer every booking requirement from the Reviews_Promos feature"),
]

MCALL=[
 ("Correctness","Product operation","Exact selected totals/discounts; correct author, target, review count and average.","Compare output with explicit calculations and SQL; do not change Expected after observing a product failure."),
 ("Reliability","Product operation","No unhandled failure on tested inputs; valid state handling; verified test-data restoration.","Report reproducible faults and all rollback results. Uptime/MTBF was not measured."),
 ("Efficiency","Product operation","First promotion price renders in under 5 seconds in the recorded local condition.","Playwright monotonic timing; no throughput/CPU/RAM or production-load claim."),
 ("Integrity","Product operation","Guests cannot write management data; users cannot mutate another author's reviews.","Negative JWT/ownership tests plus CheckDB; one script payload is not a complete security assessment."),
 ("Usability","Product operation","Clear validation/success feedback and usable layout at 390x844.","Appendix D-style UI checks; do not require all labels to be Vietnamese without an approved criterion."),
 ("Maintainability","Product revision","Traceable functions, meaningful names, useful comments and handled exceptions.","J6 static review with exact file/hook locations; no unmeasured complexity or repair-time claim."),
 ("Flexibility","Product revision","Campaign state/dates/discounts are adjustable without changing business code.","Exercise the configured state matrix; extensions and i18n completeness are not measured."),
 ("Testability","Product revision","Repeatable fixtures, case IDs, inspectable outputs, native coverage and rollback evidence.","pytest/Newman JSON/XML, SQL snapshots and screenshots; code coverage is not pass rate."),
 ("Portability","Product transition","Documented Windows local reproduction with environment options and dependency lists.","One Windows/Chrome environment was executed; no Linux/Edge compatibility claim."),
 ("Reusability","Product transition","Shared request, fixture and metadata helpers avoid repeating setup/cleanup.","Inspect tests and helpers; no numeric production-code reuse ratio is claimed."),
 ("Interoperability","Product transition","Selected React–Django–SQLite and JSON/HTTP boundaries behave consistently.","UI + API + SQL checks. Stripe, SMTP delivery and actual external AI interoperability were not exercised."),
]

PLAN=[
 ("1 Introduction, scope and objectives",[
  SCOPE,BASIS,
  "Objectives: expose reproducible business/UI/access-control defects; document exact inputs and outputs; keep test data clean; produce traceable reports and a defensible academic quality verdict.",
  "The test set is risk-based, not an exhaustive certification. Ambiguous score semantics and unapproved language/template rules remain documented requirements questions, not hidden product passes."]),
 ("2 References",[
  "Original graduation thesis: "+THESIS_URL,
  "Source and scripts: "+PROJECT_URL,
  "Mastering Software Quality Assurance: Appendices D/F, J3/J5/J6/J7 and K; IEEE 730/829-inspired planning/documentation; McCall quality factors. This report does not claim formal standards certification.",
  "The supplied SQA_CLC_H99_10.2026.xlsx Information sheet and BG HP TTTN 2 CNPM 2020 final.pdf are local course references. The Information sheet also calls for Selenium WebDriver and JMeter; the focused revision uses Playwright and does not claim those additional tools were executed."]),
 ("3 Definitions and terminology",[
  "SQA: planned processes to prevent, detect and report quality problems. QC/testing: evaluate the product through review and execution. A static review is different from a customer's review feature.",
  "PASS: all declared assertions meet Expected. FAIL: an observed output violates a defined criterion. ERROR: infrastructure/test execution fails before a reliable verdict. N/A: a documented condition is inapplicable or unresolved under the reporting convention; NOT RUN means no execution and needs a reason.",
  "Retest repeats a repaired failed case. Regression checks related working behaviour after changes. Rollback restores the BEFORE data state; it is not the same as a business transaction or simply deleting the inserted row."]),
 ("4 Roles and responsibilities",[
  "Team: "+TEAM+". The supplied work allocation has An coordinating the plan, Thang focusing on backend/API and Nguyen focusing on FE; all members review final results.",
  "RACI: plan/report — QA lead A/R, backend and FE testers C; backend tests — QA lead A, backend tester R, FE tester C; UI tests — QA lead A, FE tester R, backend tester C; defect triage and submission — QA lead A/R, both testers C. There is one Accountable role per activity.",
  "Instructor: Do Thi Bich Ngoc. Prepared for assessment; no instructor approval/signature is asserted."]),
 ("5 Standards and guidelines",[
  "Every case records ID, objective, prerequisites, input, steps where relevant, Expected, Actual, Status and a failure/unexecuted reason. PASS needs an Actual, not an explanatory reason.",
  "Use descriptive function/variable names and identifying case comments, including parameter rows. Expected must be set before execution from its declared basis; product failures are not removed merely to raise pass rate.",
  "Amounts and percentages are typed in workbooks. Counts are derived from actual run records. Preserve case/evidence identity; no source column is required—basis can be recorded in scope/notes."]),
 ("6 Quality assurance activities and test strategy",[
  "Static reviews: J3 requirements, J5 design, J6 code and J7 current test plan. Record the document version/date, exact observation, outcome and distinct error count; re-review changed artefacts.",
  "System level: browser journeys through the integrated FE/API/DB. Unit/component level: model/serializer methods and selected DRF APIClient component checks in an isolated test DB; the latter are not claimed to be pure isolated-function tests. API level: published Postman requests, response assertions, SQL CheckDB and rollback.",
  "Review validation: EP for nonblank/blank/whitespace, authenticated/guest and owner/non-owner; BVA 1/5 stars, 0/6 backend values and FE lengths 499/500/501. Unicode and literal markup are explicit text samples.",
  "Promotion decision rows: enabled+in-date+linked, disabled, expired, not-started, and unlinked. Exercise their separate conditions. An explicit before/after journey illustrates state transition; a pre-arranged state alone is only state-based testing.",
  "Nonfunctional checks: 390x844 layout, success/error feedback, one local render-time threshold, ownership/security samples and J6 maintainability/testability. Selected use cases and rule-to-case links are in the business-rule registry and workbook targets.",
  "JMeter/load, ML classification accuracy, real gateway/mail, broad browser/OS compatibility and production resource targets are not executed in this final scope."]),
 ("7 Execution controls, schedule and metrics",[
  "Entry: code boots, migrations/seed succeed, role accounts work, routes are reachable, DB backup/restore works, test dependencies are installed, and each selected acceptance criterion is stated.",
  "Revision schedule: preserve the original package; clarify/retire ambiguous or out-of-scope cases; update scripts; execute unit/component and API suites and the focused Reviews_Promos UI suite; inspect artefacts; refresh workbooks/documents and review changes before submission.",
  "Suspend on unavailable server/browser, corrupt fixture, failed cleanup or missing required configuration. Mark ERROR/NOT RUN with the reason. Resume only after the condition is corrected and rerun affected cases. Product assertion failures do not by themselves invalidate the runner.",
  "Metrics: executed=PASS+FAIL+ERROR; conclusive=PASS+FAIL; pass rate=PASS/conclusive; planned=N selected IDs; completion=executed/planned, with N/A separately stated. Statement coverage=covered declared statements/total declared statements. Do not average per-file percentages.",
  "Documentation exit: every selected case is traceable, executed or explicitly unexecuted, failures have actual/evidence, rollback is verified, all report totals reconcile and references/prompts are listed. Release gate: no open Critical defects and at least 95% conclusive pass rate; unmet release criteria mean the product is not release-ready even when the SQA report is complete."]),
 ("8 Tools, techniques and reproducibility",[
  ENVIRONMENT,COVERAGE_SCOPE,
  "Unit: cd agoda-be; python -m pytest tests/unit. API: cd api-tests; npm ci; python run_api_tests.py. System: python -m pytest -o addopts= tests/system/test_reviews_promos.py tests/system/test_reviews_promos_ext.py tests/system/test_reviews_promos_boundaries.py --junitxml=reports/system/junit_reviews_promos.xml.",
  "Start with RUN_DEMO.ps1 and README_FINAL.md. Source defaults use local settings and SQLite. SQA_DB_PATH/SQA_API_BASE/SQA_HELPER_PORT configure the live API fixture; SQA_BROWSER_EXECUTABLE can select an installed Chrome. Unit and live-system databases are separate. Do not run two snapshot-based suites concurrently on the same DB."]),
 ("9 Causal analysis and corrective action",[
  "Triage every Critical/Major finding and every repeated root cause appearing in at least two cases. Record reproduction, requirement basis, actual output, severity, impacted code and linked IDs; distinguish script/fixture mistakes from product defects.",
  "Use 5 Whys for repeated failures, such as missing ownership validation or campaign eligibility checked on only one screen. A defect ID represents one root cause; multiple failed cases may reference it. After a fix, retest the failure and run related regression cases."]),
 ("10 Third-party and supplied components",[
  "SQLite is the controlled local fixture; original architecture references MySQL, whose deployment is not claimed tested. Existing dependency caches were used where available and are not submitted as source.",
  "Stripe/payment and actual SMTP delivery are excluded. USE_AI=False returns neutral by the supplied fallback; no VisoBERT accuracy/availability result is claimed. When AI is enabled, unhandled load/inference errors remain a static-review risk requiring a real fallback/error policy."]),
 ("11 Training and report control",[
  "Training covers EP/BVA and state/decision reasoning, pytest fixtures and DB rollback, Postman assertions/SQL, FE evidence and severity/quality interpretation. The Vietnamese crash course is a personal study aid outside the English submission.",
  "Only one member submits the uncompressed files. Required: 4.docx (or 4.pdf), 4_review.xlsx, 4_system_test.xlsx, 4_unit_test.xlsx and 4_API_test.xlsx. Supporting plan/model/business rules are consolidated into the master report and may accompany the submission.",
  LLM,"Prompts and human verification process: "+PROMPTS_URL]),
]
