# GitHub Deliverable Evidence Court (v2)

Corrected resubmission of ClaimEvidenceCourt after steward rejection
(21/12/2026 submission, rejected):

> "Anyone calls resolve_case on an open claim with a caller-selected
> evidence URL. Resolution adds no domain-specific evidence checks
> beyond rerunning the prompt and agreeing on one of three labels."

v2 narrows the domain to one deterministically checkable claim type:
**"a bounty/task deliverable was completed in repo X at commit Y"** -
the real use case (bounty evidence review).

## Rejection point -> fix

| Steward point | v1 flaw | v2 fix |
|---|---|---|
| Anyone calls `resolve_case` on an open claim | No caller check, no phases | State machine `OPEN_EVIDENCE -> LOCKED -> RESOLVED` (+ one `appeal_case`). Only claimant submits/locks evidence; only reviewer closes the challenge window; `resolve_case` reverts `[EXPECTED]` in every other state. Verified on Bradbury: early resolve tx `0xfe4d2397...c340` decided `FINISHED_WITH_ERROR`. |
| Caller-selected evidence URL | One URL chosen by one side, no host/source binding, no hash | No caller URL exists. Claim is structured and immutable: repo owner/name, 40-hex commit sha, required paths, required markers, spec, claimant, reviewer, deadlines. Every fetched URL is derived in code from those fields; submitted evidence must match canonical GitHub URLs for this exact repo+commit and is frozen by sha256 root at lock. |
| No domain-specific checks; rerun prompt, agree on 1 of 3 labels | Whole verdict was one LLM prompt over page text | Check vector, mostly deterministic: commit exists (GitHub API), sha match, author date <= deadline, required paths changed, required markers present in files at the exact commit (raw by sha), frozen-evidence hash match, CI check-runs. LLM does ONE semantic sub-check (spec vs commit message/files, evidence treated as untrusted data, injection-hardened). Verdict is **derived in code** from the vector; validators rerun the whole vector and must agree on every check + verdict. |

## Bradbury cases (28/12/2026, agent wallet deployer)

All three judge the same real commit
`martin1122292/claim-evidence-court@e56eb430674389fc7a96e2451c3f31e3a03587a7`:

1. **SUPPORTED** - contract `0x0A7FDc24fba8518928ee6F920022a48A51850261`,
   resolve tx `0xf558a5970097c5ece4c1bcf50683d075a205e7e4fd70b53a30d8682fba064e29`,
   ACCEPTED / MAJORITY_AGREE, 5/5 validators. Vector: all hard checks
   PASS, ci NONE, semantic MATCH.
2. **CONTRADICTED** - contract `0x1dB841036e713fA67b17090BA5d2b509533C4037`,
   required marker `appeal_case` absent from the v1 file. Resolve tx
   `0x1a55d2b21b9809187dfef65c7bd7bc57a23bfe61dcf5dd9cff080d791fc50eb1`
   (first attempt UNDETERMINED - semantic flip; retry ACCEPTED).
   Vector: `required_markers_present=FAIL`, everything else PASS,
   semantic MATCH - verdict CONTRADICTED derived in code despite the
   LLM sub-check passing. That is the point of the redesign.
3. **INSUFFICIENT_EVIDENCE** - contract `0x2B268CDE79708e3f7CdBAd0e2dE502a6Ab79FF50`,
   resolve tx `0x5a25fe3149c5e7fd5a7f625331d2868749f9bea318431ce9463c7b9957ea33d6`,
   ACCEPTED / MAJORITY_AGREE. No evidence submitted before lock, so
   `evidence_submitted=FAIL` and the court cannot support the claim.

Explorer: https://scan.bradbury.genlayer.com/address/0x0A7FDc24fba8518928ee6F920022a48A51850261
Studio import: https://studio.genlayer.com/?import-contract=0x0A7FDc24fba8518928ee6F920022a48A51850261

Demo note: in these three cases claimant and reviewer are the same
agent wallet (one funded testnet account); the contract still enforces
role checks per transition, and outsider/early/late actions revert -
see `test_adversarial_local.py`. In production the two parties are
distinct addresses fixed at case creation.

## Files

- `github_deliverable_court.py` - v2 contract (GenVM v0.4.0 runner pin)
- `claim_evidence_court.py` - v1, kept for history
- `test_adversarial_local.py` - local adversarial tests (mocked gl):
  outsider/early resolve, non-canonical/wrong-repo/wrong-sha evidence
  URLs, late evidence after lock, role impersonation, appeal guards,
  verdict-derivation vector

Lint: `genvm-lint check` passed (3 checks) + validation passed,
6 methods (1 view, 5 write).
