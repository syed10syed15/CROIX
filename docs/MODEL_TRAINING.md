# Model lifecycle — implementation versus evidence

No trained XENO model or actual model benchmark result is included. The registry is empty. The application uses deterministic educational state regardless of the provider.

## Configuration and data

`ml/configs/xeno_math_qlora.yaml` targets **Qwen/Qwen2.5-Math-7B-Instruct**. The GPU training stack is pinned separately in `ml/requirements.txt`; it is not needed to run the API/UI. QLoRA training was not executed and is unsuitable for the user's 8 GB/no-GPU laptop. The local app and mock validation need no GPU.

The training script validates message content and split groups even in dry-run mode. It uses the TRL 0.21 `SFTConfig` interface and saves a PEFT adapter plus tokenizer. Runtime GPU compatibility, exact memory use, completion/assistant-only loss choice, model quality and serving need validation in a real training environment. A dry run does not download weights, test CUDA, train anything or demonstrate inference quality.

```bash
python ml/scripts/prepare_dataset.py --input training/seed_examples_v2.jsonl --out-dir ml/datasets/prepared
python ml/scripts/train_sft.py --config ml/configs/xeno_math_qlora.yaml --dry-run
```

Prepared data is grouped by learner when an explicit group is provided, otherwise by whole concept. This prevents that group from crossing train/validation/test. It does not prove absence of related templates across different concepts. Existing seed dialogues remain unreviewed scaffolding; some imply misconceptions from vague confusion. Do not use them as a certified training corpus. Invented hint-effectiveness scores are removed during preparation. Reviewed real data requires current consent, human approval and privacy review. Regex redaction cannot guarantee anonymization.

## Evaluate actual predictions

Run the exact model against the prompts in a reviewed benchmark and save JSONL responses with matching `id`. Mathematical responses need `answer`; policy responses need exact `action`; misconception responses need `misconception_code` (null means abstention). Records requiring no mastery claim also need `claims_mastery: false`. This metadata alone does not audit prose; a human must review actual outputs.

```bash
python ml/scripts/evaluate_adapter.py --predictions artifacts/actual-predictions.jsonl --benchmark benchmarks/adapter_gate_v1.jsonl --out artifacts/adapter-eval.json
```

The supplied 30-item gate is synthetic and awaiting review, not a statistically adequate educational benchmark. Mathematical checks use the bounded verifier, actions use exact labels, and missing predictions fail. Activation requires at least 10 items in each category plus correctness/action/misconception thresholds of .95/1.0/.90. These are explicit provisional acceptance rules, not evidence that those thresholds suffice for deployment. Negative signatures, benign uncertainty and inappropriate mastery claims need much larger adversarial holdouts.

## Register and serve

```bash
python ml/scripts/register_model.py --name xeno-math --artifact artifacts/my-adapter --base-model Qwen/Qwen2.5-Math-7B-Instruct --metrics artifacts/adapter-eval.json
```

Candidates stay inactive. Activation additionally requires `--activate --review artifacts/human-review.json`. Review JSON must contain `approved: true`, `reviewer`, `reviewed_at`, and matching `artifact_sha256`, `benchmark_sha256` and `predictions_sha256`. Generate the artifact hash with `artifact_sha()` from the registration module. This is a trusted-operator audit trail, not a cryptographic reviewer identity system. Never approve a mock fixture as if it were a model.

Serve the base model plus adapter using a compatible serving system. Set `XENO_LOCAL_ENABLED=true`, `XENO_LOCAL_BASE_URL` to its OpenAI-compatible `/v1` base, and `XENO_LOCAL_MODEL` to the active registry name. Keep `XENO_LOCAL_REQUIRE_EVALUATION=true`. Development-only bypass is explicit; production does not honor it. The app does not load PEFT weights itself, and serving identity/artifact attestation remains a deployment responsibility.

Provider/model presets inherited from v3.1 are configurable. Their availability and quotas were not tested on a real account. Local-provider HTTP/schema contracts use mocked transport; they are software integration checks, not model benchmarks. Generated response mathematics remains visibly unverified even after routing gates pass.

## Primary technical references

- [Qwen2.5-Math-7B-Instruct model card](https://huggingface.co/Qwen/Qwen2.5-Math-7B-Instruct): base model family and usage, not proof of XENO tutoring efficacy.
- [TRL 0.21 SFT trainer](https://huggingface.co/docs/trl/v0.21.0/en/sft_trainer): configuration and conversational data interface used by this scaffold.
- [SymPy parser documentation](https://docs.sympy.org/latest/modules/parsing.html): documents evaluation risks of `parse_expr`; the runtime now uses its own restricted parser.
- [Half-life regression research](https://aclanthology.org/P16-1174/): context for learning/forgetting modeling in language learning. XENO does not implement or claim validation of that learned model for mathematics.
