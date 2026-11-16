# 20 — Auditor (mistakes, failures, improvements) — PROPOSE ONLY
Runs at the end of every session: `python tools/audit.py`.
Checks: test suite, failed Telegram/GitHub runs, missing report fields (launch dates, sales scope,
differentiation, quoted prices), blocked/stuck categories, provider limits, products without sales data,
dominant reject reasons (filter earlier), plus anything the session noticed (wrong numbers, bad links,
rejected-then-resent products, Ali's corrections).
Output: research/proposals/<date>.md + a Telegram "🛠 Audit" message with numbered proposals.

**APPROVAL RULE (Ali, 2026-11-15): no change to code, thresholds, rules, prompts or schedules without
Ali's explicit approval in chat ("approve 1, 3").** Bug fixes that restore already-approved behaviour
are also proposed first. Record the decision (APPROVED / REJECTED + date) in the proposals file.
Exception: none. Research data (coverage, product DB, reports) is not "a change" and keeps flowing.
