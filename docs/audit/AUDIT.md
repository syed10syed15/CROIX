# Canonical v3.1 audit (completed before architectural changes)

Scope: all 205 first-party files, Python definitions/imports, JS/JSX behavior, CSS rules,
configuration, migrations, tests, scripts, documentation, and every JSONL record.
The source inventory records hashes, sizes, definitions, and limitation markers for each file.
Bundled third-party dependencies are classified rather than claimed as a source-code security audit.
20,057 dependency/cache/private/runtime files were excluded from the working source tree;
the original archive is unchanged. Private .env and database contents are not redistributed.

## Reproduced baseline

39 backend tests passed. React production build passed. Frontend test command failed:
no tests exist. The 140-item verifier regression passed (mostly expected-answer self-comparison).
This measures engineering consistency, not model accuracy or learning.
The original release reports are inherited historical claims, not results of this release.

## Findings and required corrections

| ID | Severity | Component | Finding | Completion evidence |
|---|---|---|---|---|
| A01 | Critical | knowledge / evidence_engine | 206 unobserved skills have preset mastery; neutral increases confidence; indirect prerequisite updates have no evidence | Cold-start, neutral, no-transfer-credit, replay tests |
| A02 | Critical | learning pipeline | Same diagnostic also processed as LLM evidence; unsupported proposals directly change state | Single observation identity, source gating, quotation tests |
| A03 | High | evaluator | Parser errors and conceptual uncertainty become failures; keywords accept negated reasoning; all wrong answers get a preset misconception | Tri-state rubric tests, adversarial conceptual benchmark |
| A04 | High | diagnostic bank | Equivalent expression accepted for factoring; many skills have one/no probe; answer leaks in prompts; generic repeats under new keys | Form-sensitive checks, alternate items, honest coverage report |
| A05 | Critical | SymPy / Lean | Raw parse_expr uses eval on user input; no SymPy deadline; Lean runs source without isolation; proofs ignore target statement | Safe grammar, bounded process, theorem anchoring, disable unsandboxed Lean |
| A06 | High | learner memory | No review scheduler, forgetting model, retention checks or intervention outcome measurement | Fake-clock longitudinal tests and linked pre/post/delayed evidence |
| A07 | High | pedagogy | Unknown prerequisites treated as likely root gaps; LLM decomposition changes diagnostic frontier; limited explanation provenance | Deterministic policy trace, graph-path evidence, no causal certainty |
| A08 | High | curriculum | DAG/count tested but pedagogical direction unreviewed; variables after expressions, linear equations disconnected from balance; factored quadratic path coarse | Edge rationales, DAG/alias tests, educator review still required |
| A09 | High | UI | Generated mastery trend, fallback confidence, unknown coerced to scores; diagnostics API mismatch; history cards do not resume; session not cleared at logout | Rendered UI tests + end-to-end walkthrough |
| A10 | High | concurrency | prepare_turn commits before generation; no turn idempotency; retries mutate twice; missing conversation silently creates one | Atomic turn receipt, stale-state conflict, replay/concurrency tests |
| A11 | High | auth / privacy | SQLite foreign keys off; deleted user's retained training text; raw evidence write trusts learner; no auth throttling; refresh replay not family-revoked | Isolation/deletion, spoofing, token/replay tests |
| A12 | High | model router | Explicit provider selection inconsistently honored; malformed JSON accepted; no registry activation gate; stream read timeouts unlimited | Schema validation, bounded timeout, failover, registry contract tests |
| A13 | High | training | Export accepts unreviewed data and stale consent; split fingerprint does not prevent related-dialogue leakage; adapter evaluator uses substring match and wrong expected key | Consent/review gates, grouped splits, exact/math evaluation tests |
| A14 | Medium | operations | Docker compose API build context wrong; import-time schema mutations; startup versions disagree; migration vs create_all drift | Migration parity, startup/readiness and reproducible install tests |
| A15 | Medium | worker / budget | Worker only prints jobs; evaluation/events packages empty; unknown model costs recorded as zero; monthly budget not enforced | Explicitly disable unsupported jobs, report unknown cost; future operational gates |
| A16 | Medium | duplication / docs | Shadowed app/ai.py, redundant provider accessor, 68 repeated CSS selectors, historical reports and status overstate completion | Remove dead ambiguity, preserve visuals, update authoritative status |
| A17 | Medium | miscellaneous UI | OAuth placeholders, static healthy notifications, unused command search, settings actions absent | Remove unsupported controls/claims or wire them explicitly |

## Scope of assurance

Static audit is not a penetration test or dependency certification. Baseline tests mostly check
routing, counts and direct verifier examples; no real-learner study or model benchmark was run.
No GPU/model weights were supplied. Real learner validation and educator review cannot be
replaced by synthetic test data.


## Release follow-through

Current implementations and unresolved gates are documented in `../IMPLEMENTATION_STATUS.md`; validation evidence is in `../TESTING.md` and `../../artifacts/`. `release-delta.json` records changed, retained and new source files. The original archive and pre-change audit inventory were not replaced. Remaining duplication, sparse content, unreviewed pedagogy, blocked dependency scanning and unrun deployment/model/learner validation are explicit limitations, not completed capabilities.
