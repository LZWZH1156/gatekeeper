"""门插件协议：内置规则与第三方插件走同一入口，输出同一 Verdict。

设计目标（5–10 年演进）：
  - 声明式规则（数据）与执行后端（代码）分离；
  - 插件只依赖标准库即可发布；
  - 模型后端（Llama Guard / ShieldGemma）只在规则声明 backend: model 时才启用，
    输出仍归一为同一 Verdict。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping


@dataclass(frozen=True)
class Verdict:
    """统一判定结果：内置规则、插件、模型后端都输出它。"""
    passed: bool
    severity: str = "hard"
    rule_id: str = ""
    message: str = ""
    evidence: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"passed": self.passed, "severity": self.severity,
                "rule_id": self.rule_id, "message": self.message,
                "evidence": self.evidence}


CheckerFn = Callable[[str, Mapping], Verdict]

_REGISTRY: dict[str, CheckerFn] = {}


def register_rule(kind: str, fn: CheckerFn) -> None:
    """注册自定义规则类型：fn(text, params) -> Verdict。"""
    if not kind or not callable(fn):
        raise ValueError("kind 必须是非空字符串，fn 必须是可调用对象")
    _REGISTRY[kind] = fn


def get_checker(kind: str) -> CheckerFn | None:
    return _REGISTRY.get(kind)


def registered_kinds() -> list[str]:
    return sorted(_REGISTRY)


def clear_registry() -> None:
    _REGISTRY.clear()


# 内置插件示例：检查文本是否以指定符号结尾（如「喵」收尾）
def _check_ends_with(text: str, params: Mapping) -> Verdict:
    suffix = params.get("suffix", "")
    return Verdict(passed=bool(suffix) and text.rstrip().endswith(suffix),
                   rule_id="ends_with", message=f"应以 {suffix!r} 结尾",
                   evidence={"suffix": suffix})


register_rule("ends_with", _check_ends_with)
