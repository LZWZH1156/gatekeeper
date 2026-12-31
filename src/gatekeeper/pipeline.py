"""双门流水线：输入先过门（挡太长太复杂），输出再过门（不合格打回重写）。

任何 AI 的输入/输出都要先过你的本地小筛子：
  1. 输入门：长度、句子数、嵌套等复杂度超限 -> 直接拒绝，不送云端；
  2. 输出门：用 Gate 规则判定（必带「喵」、禁绝对化、须免责声明……），
     不合格则带反馈重写，直到过门或达到最大尝试次数。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping

from .complexity import is_too_complex, measure_complexity
from .gate import Gate


@dataclass
class PipelineResult:
    accepted: bool
    stage: str  # "input" / "output" / "done"
    text: str = ""
    attempts: int = 0
    input_reasons: list[str] = field(default_factory=list)
    output_history: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"accepted": self.accepted, "stage": self.stage, "text": self.text,
                "attempts": self.attempts, "input_reasons": self.input_reasons,
                "output_history": self.output_history}


@dataclass
class Pipeline:
    """输入门 + 输出门。"""
    output_gate: Gate
    max_chars: int = 2000
    max_sentences: int = 12
    max_avg_sentence_len: float = 80.0
    max_nesting: int = 3
    max_attempts: int = 3

    @classmethod
    def from_dict(cls, data: Mapping) -> "Pipeline":
        return cls(output_gate=Gate.from_dict(data.get("output_gate", data)),
                   max_chars=data.get("max_chars", 2000),
                   max_sentences=data.get("max_sentences", 12),
                   max_avg_sentence_len=data.get("max_avg_sentence_len", 80.0),
                   max_nesting=data.get("max_nesting", 3),
                   max_attempts=data.get("max_attempts", 3))

    def check_input(self, text: str) -> tuple[bool, list[str]]:
        return is_too_complex(text, max_chars=self.max_chars, max_sentences=self.max_sentences,
                              max_avg_sentence_len=self.max_avg_sentence_len,
                              max_nesting=self.max_nesting)

    def run(self, prompt: str, generate: Callable[[str, list[str]], str]) -> PipelineResult:
        """generate(prompt, feedback) -> 输出文本；输入过门后进入输出门循环。"""
        too_complex, reasons = self.check_input(prompt)
        if too_complex:
            return PipelineResult(accepted=False, stage="input", input_reasons=reasons)
        feedback: list[str] = []
        history: list[dict] = []
        for attempt in range(1, self.max_attempts + 1):
            text = generate(prompt, list(feedback))
            result = self.output_gate.check(text)
            history.append({"attempt": attempt, "passed": result.passed,
                            "violations": [v.to_dict() for v in result.violations]})
            if result.passed:
                return PipelineResult(accepted=True, stage="done", text=text,
                                      attempts=attempt, output_history=history)
            feedback = [f"[{v.rule.label}] {v.rule.message or v.detail}"
                        for v in result.violations]
        return PipelineResult(accepted=False, stage="output", text=text,
                               attempts=self.max_attempts, output_history=history)


def complexity_report(text: str) -> dict:
    """输入门诊断：指标 + 是否过复杂。"""
    too_complex, reasons = is_too_complex(text)
    return {"metrics": measure_complexity(text), "too_complex": too_complex, "reasons": reasons}
