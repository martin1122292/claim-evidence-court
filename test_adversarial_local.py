"""Local adversarial tests for GitHubDeliverableCourt v2 (mocked gl).
Covers the steward rejection points without network/consensus:
early resolve, outsider actions, non-canonical evidence URL, late
evidence after lock, verdict derivation from check vector.
"""
import sys, types

# --- mock genlayer module ---
gl = types.ModuleType("genlayer")
types_mod = types.ModuleType("genlayer.types")

class Address(str):
    pass

class DynArray(list):
    def __class_getitem__(cls, item):
        return cls

class UserError(Exception):
    def __init__(self, data):
        self.data = data
        super().__init__(data)

class VMError(Exception):
    def __init__(self, message):
        self.message = message
        super().__init__(message)

class Return:
    def __init__(self, calldata):
        self.calldata = calldata

def _deco(fn=None, **kw):
    return fn if fn else (lambda f: f)

class _Public:
    view = staticmethod(_deco)
    write = staticmethod(_deco)

class _Contract:
    pass

gl.contract = types.SimpleNamespace(Contract=_Contract)
gl.public = _Public
gl.vm = types.SimpleNamespace(UserError=UserError, VMError=VMError, Return=Return,
                              Result=object, run_nondet=lambda l, v: l())
gl.message = types.SimpleNamespace(sender_address=Address("0x" + "1" * 40))
gl.nondet = types.SimpleNamespace()
types_mod.Address = Address
types_mod.DynArray = DynArray; gl.storage = types.SimpleNamespace(DynArray=DynArray)
types_mod.TreeMap = dict
types_mod.u256 = int
sys.modules["genlayer"] = gl
sys.modules["genlayer.types"] = types_mod
storage_mod = types.ModuleType("genlayer.storage"); storage_mod.DynArray = DynArray; sys.modules["genlayer.storage"] = storage_mod

sys.path.insert(0, ".")
import github_deliverable_court as m

CLAIMANT = Address("0x" + "1" * 40)
REVIEWER = Address("0x" + "2" * 40)
OUTSIDER = Address("0x" + "3" * 40)
SHA = "e56eb430674389fc7a96e2451c3f31e3a03587a7"
HASH = "a" * 64
URL = f"https://raw.githubusercontent.com/martin1122292/claim-evidence-court/{SHA}/claim_evidence_court.py"

def fresh():
    # DynArray fields are class-level in GenVM; emulate instance storage
    c = m.GitHubDeliverableCourt.__new__(m.GitHubDeliverableCourt)
    c.required_paths = DynArray(); c.required_markers = DynArray()
    c.evidence_urls = DynArray(); c.evidence_hashes = DynArray()
    c.verdict_history = DynArray()
    gl.message.sender_address = CLAIMANT
    c.__init__("martin1122292", "claim-evidence-court", SHA,
               "claim_evidence_court.py", "resolve_case",
               "Deliver reusable evidence-verdict contract",
               REVIEWER, "2026-12-21", "2026-12-28")
    return c

def expect_revert(fn, label):
    try:
        fn()
    except UserError as e:
        assert "[EXPECTED]" in e.data, (label, e.data)
        print(f"PASS revert: {label} -> {e.data[:80]}")
        return
    raise AssertionError(f"expected revert: {label}")

c = fresh()
# 1. Anyone/claimant resolving an OPEN claim -> revert (steward point 1)
gl.message.sender_address = OUTSIDER
expect_revert(c.resolve_case, "outsider resolve OPEN")
gl.message.sender_address = CLAIMANT
expect_revert(c.resolve_case, "claimant resolve OPEN")
# 2. Outsider cannot submit/lock/confirm
gl.message.sender_address = OUTSIDER
expect_revert(lambda: c.submit_evidence(URL, HASH), "outsider submit evidence")
expect_revert(c.lock_evidence, "outsider lock")
# 3. Caller-selected non-canonical URL -> revert (steward point 2)
gl.message.sender_address = CLAIMANT
expect_revert(lambda: c.submit_evidence("https://example.com/fake", HASH), "non-canonical URL")
expect_revert(lambda: c.submit_evidence(
    "https://github.com/other/repo/commit/" + SHA, HASH), "wrong repo URL")
expect_revert(lambda: c.submit_evidence(
    "https://github.com/martin1122292/claim-evidence-court/commit/" + "0" * 40, HASH),
    "wrong sha URL")
# bad sha in constructor
expect_revert(lambda: m.GitHubDeliverableCourt(
    "a", "b", "xyz", "f.py", "m", "spec", REVIEWER, "2026-12-21", "2026-12-28"),
    "bad commit sha")
# 4. Happy path to LOCKED; late evidence + claimant-only resolve blocked
c.submit_evidence(URL, HASH)
c.lock_evidence()
assert c.status == "LOCKED" and len(c.frozen_evidence_root) == 64
expect_revert(lambda: c.submit_evidence(URL, HASH), "late evidence after lock")
expect_revert(c.resolve_case, "resolve before reviewer confirm")
gl.message.sender_address = CLAIMANT
expect_revert(lambda: c.reviewer_confirm(False), "claimant posing as reviewer")
gl.message.sender_address = REVIEWER
c.reviewer_confirm(False)
assert c.reviewer_confirmed
# 5. Appeal guards
expect_revert(c.appeal_case, "appeal before resolution")
# 6. Verdict derivation (steward point 3): code-derived, not LLM label
base = {k: "PASS" for k in ("commit_exists", "sha_match", "commit_by_deadline",
        "required_paths_changed", "required_markers_present", "evidence_hash_match")}
base.update(ci_status="NONE", semantic_spec_match="MATCH")
assert m._derive_verdict(base) == "SUPPORTED"
for k in list(base):
    v = dict(base); v[k] = "FAIL"
    if k in ("ci_status",):
        assert m._derive_verdict(v) == "CONTRADICTED", k
    elif k == "semantic_spec_match":
        v[k] = "MISMATCH"; assert m._derive_verdict(v) == "CONTRADICTED"
        v[k] = "UNCLEAR"; assert m._derive_verdict(v) == "INSUFFICIENT_EVIDENCE"
    else:
        assert m._derive_verdict(v) == "CONTRADICTED", k
v = dict(base); v["commit_exists"] = "UNKNOWN"
assert m._derive_verdict(v) == "INSUFFICIENT_EVIDENCE"
print("PASS verdict derivation vector")
print("ALL ADVERSARIAL TESTS PASS")
