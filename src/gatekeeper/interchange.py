"""统一判定 schema：gatekeeper 与 medverify 互通的判定信封。

两边各自独立演进，只共享数据接口（JSON），不共享代码：
  - gatekeeper 输出：风格/合规判定（passed、rule_id、severity）；
  - medverify 输出：事实判定（SUPPORTED / UNSUPPORTED / CONTRADICTED / UNVERIFIABLE）。
两者都可转成 VerdictEnvelope，拼成“事实门 + 风格门”双层流水线。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping


@dataclass
class VerdictEnvelope:
    """统一判定信封（schema v1）。"""
    schema_version: int = 1
    stage: str = "output"  # input / output
    source: str = "gatekeeper"  # gatekeeper / medverify
    passed: bool = True
    verdict: str = "PASS"  # PASS / REJECT / SUPPORTED / UNSUPPORTED / CONTRADICTED / UNVERIFIABLE
    rule_id: str = ""
    severity: str = "hard"
    message: str = ""
    evidence: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"schema_version": self.schema_version, "stage": self.stage,
                "source": self.source, "passed": self.passed, "verdict": self.verdict,
                "rule_id": self.rule_id, "severity": self.severity,
                "message": self.message, "evidence": self.evidence}

    @classmethod
    def from_dict(cls, data: Mapping) -> "VerdictEnvelope":
        return cls(schema_version=data.get("schema_version", 1),
                   stage=data.get("stage", "output"),
                   source=data.get("source", "gatekeeper"),
                   passed=bool(data.get("passed", True)),
                   verdict=data.get("verdict", "PASS"),
                   rule_id=data.get("rule_id", ""),
                   severity=data.get("severity", "hard"),
                   message=data.get("message", ""),
                   evidence=dict(data.get("evidence", {})))


def from_gate_result(result, gate_name: str = "gate") -> list[VerdictEnvelope]:
    """GateResult -> 信封列表：通过则一条 PASS，否则每条违规一条 REJECT。"""
    if result.passed:
        return [VerdictEnvelope(stage="output", source="gatekeeper", passed=True,
                                verdict="PASS", rule_id=gate_name, severity="hard")]
    out = []
    for v in result.violations:
        out.append(VerdictEnvelope(stage="output", source="gatekeeper", passed=False,
                                   verdict="REJECT", rule_id=v.rule.label,
                                   severity=v.rule.severity,
                                   message=v.rule.message or v.detail,
                                   evidence={"kind": v.rule.kind, "detail": v.detail}))
    return out


def from_medverify_verdict(claim_verdict: Mapping) -> VerdictEnvelope:
    """medverify 的四态判定 -> 信封（SUPPORTED 视为通过，其余不通过）。"""
    verdict = str(claim_verdict.get("verdict", "UNVERIFIABLE")).upper()
    return VerdictEnvelope(stage="output", source="medverify",
                           passed=(verdict == "SUPPORTED"), verdict=verdict,
                           rule_id=str(claim_verdict.get("claim_id", "")),
                           severity="hard",
                           message=str(claim_verdict.get("reason", "")),
                           evidence={"claim": claim_verdict.get("claim", ""),
                                     "evidence_chunk_ids": list(claim_verdict.get("evidence_chunk_ids", []))})


def combine(envelopes: list[VerdictEnvelope]) -> bool:
    """双层流水线总判定：全部通过才算通过（事实门 + 风格门）。"""
    return all(e.passed for e in envelopes) if envelopes else True
