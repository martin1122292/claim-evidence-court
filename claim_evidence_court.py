# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }

import genlayer as gl
from genlayer.types import *
import json

# ClaimEvidenceCourt - standalone reusable Intelligent Contract (21/12/2026)
# Anyone opens a case: a factual claim + one public evidence URL.
# Leader and validators independently fetch the evidence and judge the claim.
# Consensus compares the stable verdict enum exactly - never free text,
# never a raw confidence number - so agreement cannot straddle a threshold.
# Verdicts: SUPPORTED / CONTRADICTED / INSUFFICIENT_EVIDENCE.

ERROR_EXPECTED = "[EXPECTED]"
ERROR_EXTERNAL = "[EXTERNAL]"
ERROR_TRANSIENT = "[TRANSIENT]"
ERROR_LLM = "[LLM_ERROR]"
VERDICTS = ("SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE")


def _error_text(err) -> str:
    if isinstance(err, gl.vm.UserError):
        return err.data if isinstance(err.data, str) else str(err.data)
    if isinstance(err, gl.vm.VMError):
        return err.message
    return ""


def _handle_leader_error(leaders_res, leader_fn) -> bool:
    leader_msg = _error_text(leaders_res)
    try:
        leader_fn()
        return False
    except gl.vm.UserError as e:
        validator_msg = _error_text(e)
        if validator_msg.startswith(ERROR_EXPECTED) or validator_msg.startswith(ERROR_EXTERNAL):
            return validator_msg == leader_msg
        if validator_msg.startswith(ERROR_TRANSIENT) and leader_msg.startswith(ERROR_TRANSIENT):
            return True
        return False
    except Exception:
        return False


def _parse_verdict(analysis) -> dict:
    if not isinstance(analysis, dict):
        raise gl.vm.UserError(f"{ERROR_LLM} Non-dict response")
    verdict = str(analysis.get("verdict", "")).strip().upper()
    if verdict not in VERDICTS:
        raise gl.vm.UserError(f"{ERROR_LLM} Bad verdict: {verdict}")
    return {"verdict": verdict, "reasoning": str(analysis.get("reasoning", ""))[:500]}


class ClaimEvidenceCourt(gl.contract.Contract):
    owner: Address
    claim: str
    evidence_url: str
    status: str
    verdict: str
    reasoning: str

    def __init__(self, claim: str, evidence_url: str):
        self.owner = gl.message.sender_address
        self.claim = claim
        self.evidence_url = evidence_url
        self.status = "open"
        self.verdict = ""
        self.reasoning = ""

    @gl.public.view
    def get_case(self) -> dict:
        return {"claim": self.claim, "evidence_url": self.evidence_url,
                "status": self.status, "verdict": self.verdict,
                "reasoning": self.reasoning}

    @gl.public.write
    def resolve_case(self) -> dict:
        if self.status != "open":
            raise gl.vm.UserError(f"{ERROR_EXPECTED} Already resolved")
        claim = self.claim
        url = self.evidence_url

        def leader_fn():
            res = gl.nondet.web.get(url)
            if 400 <= res.status < 500:
                raise gl.vm.UserError(f"{ERROR_EXTERNAL} Evidence returned {res.status}")
            if res.status >= 500:
                raise gl.vm.UserError(f"{ERROR_TRANSIENT} Evidence unavailable {res.status}")
            body = res.body.decode("utf-8", errors="ignore")[:12000]
            prompt = (
                "Judge this factual claim ONLY from the evidence text below. "
                "If the evidence directly supports it: SUPPORTED. If it directly "
                "contradicts it: CONTRADICTED. Otherwise INSUFFICIENT_EVIDENCE. "
                "Do not use outside knowledge. Return ONLY JSON "
                "{\"verdict\": \"...\", \"reasoning\": \"<one sentence citing evidence>\"}.\n"
                "CLAIM: " + claim + "\nEVIDENCE: " + body)
            return _parse_verdict(gl.nondet.exec_prompt(prompt, response_format="json"))

        def validator_fn(leaders_res: gl.vm.Result) -> bool:
            if not isinstance(leaders_res, gl.vm.Return):
                return _handle_leader_error(leaders_res, leader_fn)
            mine = leader_fn()
            return leaders_res.calldata.get("verdict") == mine["verdict"]

        result = gl.vm.run_nondet(leader_fn, validator_fn)
        self.status = "resolved"
        self.verdict = result["verdict"]
        self.reasoning = result["reasoning"]
        return self.get_case()
