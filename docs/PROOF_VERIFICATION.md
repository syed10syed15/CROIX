> Historical v3.1 reference. For current behavior and validation use [Architecture](ARCHITECTURE.md), [Implementation status](IMPLEMENTATION_STATUS.md), and [Testing](TESTING.md). Some features and claims below are superseded.

# Formal Proof Verification

Xeno exposes `/api/v1/proof/capabilities` and `/api/v1/proof/verify`.

## Adapters
- **SymPy derivation adapter:** checks whether school-style algebra/equation lines preserve mathematical equivalence.
- **Lean 4 CLI adapter:** optional formal verifier. It activates only when a `lean` executable is installed/configured.

## Safety boundary
The Lean adapter writes source to a temporary directory, calls the executable directly without `shell=True`, uses a restricted environment, caps source/output, and enforces a hard timeout. Production deployments should run Lean in a dedicated sandbox container/VM with CPU, memory, process, filesystem, and network restrictions.

## Important limitation
SymPy derivation checking is not a general theorem prover. Lean integration can formally check Lean source, but natural-language arbitrary proofs still require translation/authoring into a formal language and trusted theorem libraries.
