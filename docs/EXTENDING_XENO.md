> Historical v3.1 reference. For current behavior and validation use [Architecture](ARCHITECTURE.md), [Implementation status](IMPLEMENTATION_STATUS.md), and [Testing](TESTING.md). Some features and claims below are superseded.

# Extension Points

## Add a fourth learning engine

Implement `BaseEngine.plan()` in `app/modes/<engine>.py`, add it to `ENGINES`, define its phase defaults in `learner/session_state.py`, extend the `ModeName` schema, router policy, tests, and API docs. The new engine automatically gains access to the shared learner intelligence tables.

## Add a new model provider

Implement `LLMProvider` (`generate_text`, `generate_structured`, `stream_text`) and add routing rules in `ai/model_router.py`. Keep provider selection task-based; do not hardcode model calls inside mode engines.

## Add a new math skill

Add `SkillMeta` to `knowledge.py`, connect prerequisites, define misconception codes, add at least two diagnostic variants where possible, add benchmark coverage, then run graph/engine tests. Avoid adding broad prerequisite edges simply because concepts are generally related; edges should represent causal learning dependencies.

## Future formal-proof engine

The current SymPy verifier is appropriate for symbolic equivalence and algebra/calculus checks, not complete proofs. A future `ProofVerifier` can use Lean/Isabelle/Coq and expose the same verifier result contract.
