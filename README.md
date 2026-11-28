# Agoda SQA - current focused revision, 28 November 2026

Use `ReSQA-main/README_FINAL.md`, `Final/4_system_test.xlsx`, `Final/4_unit_test.xlsx`, `Final/4_API_test.xlsx` and `Final/4_review.xlsx` on this branch. This revision verifies Reviews_Promos against unchanged application business code. Other root packages and `LEGACY_README_20261118.md` are historical and describe different scopes/counts; do not combine their coverage with this revision.

Focused results: System 49 = 43 PASS / 6 FAIL; Unit/component Promotions + Reviews 73 = 52 PASS / 21 FAIL; API Promotions + Reviews 64 = 44 PASS / 20 FAIL. All focused cleanup checks succeeded. Full unit suite: 228 cases; full API suite: 214 cases. Native statement coverage: 1904/3005 = 63.36%, 15 named business files. This is not the historical 589-case suite.

Scripts, native coverage/JUnit and sanitized per-case summaries are included. Raw Newman JSON containing local JWTs and all local databases are excluded. Original thesis is at `ReSQA-main/Đồ án tốt nghiệp.pdf`. The Vietnamese HTML/PDF study aid is in `Study_Reviews_Promos_20261128/`.

The latest user scope excluded the contribution/self-grade table and a complete rewrite of the Word/plan reports. This branch does not assert full submission compliance or Selenium/JMeter/real Stripe/enabled-AI execution. See `ReSQA-main/PROMPTS_USED.md` for assistance disclosure.
