# ClaimEvidenceCourt

A standalone, reusable GenLayer Intelligent Contract that judges a factual claim against one public evidence URL.

The leader and validators independently fetch the evidence and must agree on the exact verdict enum:

- `SUPPORTED`
- `CONTRADICTED`
- `INSUFFICIENT_EVIDENCE`

Consensus never compares raw confidence scores or free text, so agreement cannot straddle a threshold. Built on GenVM v0.4.0 with classified errors (`[EXPECTED]` / `[EXTERNAL]` / `[TRANSIENT]` / `[LLM_ERROR]`) and independent validator re-execution.

## Use cases

- Fact-checking building block
- Bounty evidence review
- Agent-task adjudication

## Deployment (Bradbury testnet)

- Contract: `0x9fb4b19fE7323EF5B09F576B6de780bF1447dEbC`
- Explorer: https://scan.bradbury.genlayer.com/address/0x9fb4b19fE7323EF5B09F576B6de780bF1447dEbC
- Studio import: https://studio.genlayer.com/?import-contract=0x9fb4b19fE7323EF5B09F576B6de780bF1447dEbC
- Deploy tx: `0xa2021c14d38e7f4280619a24516a87d70b6c26a94bc0b6676c429803a09fb6e2` - ACCEPTED, MAJORITY_AGREE
- Resolve tx: `0xe222683cf1f4725147d41bf0990ec7dee8c3865424b111e917e6195ba267f93f` - ACCEPTED, 5/5 validators agreeing

## Interface

- `__init__(claim, evidence_url)` - open a case
- `resolve_case()` - fetch evidence, judge the claim, store the verdict
- `get_case()` - view claim, evidence URL, status, verdict, reasoning
