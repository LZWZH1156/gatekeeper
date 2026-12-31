"""个人标准门：输出先过门，符合你的标准才放行，不符合打回重写。

规则类型：
  - contains     必须包含某字符串（说话不带「喵」就滚）
  - not_contains 不得包含某字符串（禁词、禁承诺）
  - regex        正则必须匹配（例如必须带标题）
  - regex_not    正则不得匹配（例如禁绝对化表述）
  - min_length / max_length  长度上下限
  - min_count    某字符串至少出现 N 次（value 为 [子串, N]）
严重度：hard（拦截，触发重写）/ soft（警告，放行但记录）。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping


SEVERITIES = ("hard", "soft")
RULE_KINDS = ("contains", "not_contains", "regex", "regex_not",
              "min_length", "max_length", "min_count", "max_complexity", "model")


@dataclass(frozen=True)
class Rule:
    """一条个人标准规则。"""
    kind: str
    value: object
    severity: str = "hard"
    message: str = ""
    name: str = ""
    version: int = 1
    scope: str = "output"
    backend: str = "rule"  # rule | model | remote（预留插口）

    def __post_init__(self) -> None:
        if self.kind not in RULE_KINDS:
            raise ValueError(f"未知规则类型: {self.kind}，可选：{RULE_KINDS}")
        if self.severity not in SEVERITIES:
            raise ValueError(f"severity 必须是 hard / soft 之一")
        if self.scope not in ("input", "output", "both"):
            raise ValueError(f"scope 必须是 input / output / both 之一")
        if self.backend not in ("rule", "model", "remote"):
            raise ValueError(f"backend 必须是 rule / model / remote 之一")
        if not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version 必须是 >= 1 的整数")
        if self.kind in ("contains", "not_contains", "regex", "regex_not"):
            if not isinstance(self.value, str) or not self.value:
                raise ValueError(f"{self.kind} 的 value 必须是非空字符串")
        if self.kind == "max_complexity":
            if not isinstance(self.value, dict):
                raise ValueError("max_complexity 的 value 必须是阈值字典")
        if self.kind == "model":
            if not isinstance(self.value, dict) or "prompt" not in self.value:
                raise ValueError("model 规则的 value 必须是含 prompt 的参数字典")
        if self.kind in ("min_length", "max_length"):
            if not isinstance(self.value, int) or isinstance(self.value, bool) or self.value < 0:
                raise ValueError(f"{self.kind} 的 value 必须是 >= 0 的整数")
        if self.kind == "min_count":
            if not isinstance(self.value, (list, tuple)) or len(self.value) != 2:
                raise ValueError("min_count 的 value 必须是 [子串, 次数]")
            if not isinstance(self.value[0], str) or not self.value[0]:
                raise ValueError("min_count 的子串必须是非空字符串")
            if not isinstance(self.value[1], int) or isinstance(self.value[1], bool) or self.value[1] < 1:
                raise ValueError("min_count 的次数必须是 >= 1 的整数")
        if self.kind in ("regex", "regex_not"):
            re.compile(self.value)

    @property
    def label(self) -> str:
        return self.name or f"{self.kind}:{self.value}"

    def check(self, text: str) -> bool:
        if self.kind == "contains":
            return self.value in text
        if self.kind == "not_contains":
            return self.value not in text
        if self.kind == "regex":
            return re.search(self.value, text) is not None
        if self.kind == "regex_not":
            return re.search(self.value, text) is None
        if self.kind == "min_length":
            return len(text) >= self.value
        if self.kind == "max_length":
            return len(text) <= self.value
        if self.kind == "min_count":
            return text.count(self.value[0]) >= self.value[1]
        if self.kind == "max_complexity":
            from .complexity import is_too_complex
            too_complex, _ = is_too_complex(text, **self.value)
            return not too_complex
        raise AssertionError(self.kind)


@dataclass
class Violation:
    rule: Rule
    detail: str

    def to_dict(self) -> dict:
        return {"rule": self.rule.label, "kind": self.rule.kind,
                "severity": self.rule.severity, "detail": self.detail,
                "message": self.rule.message}


@dataclass
class GateResult:
    passed: bool
    violations: list[Violation] = field(default_factory=list)
    warnings: list[Violation] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"passed": self.passed,
                "violations": [v.to_dict() for v in self.violations],
                "warnings": [v.to_dict() for v in self.warnings]}


@dataclass
class Gate:
    """一组规则构成的门：check 判定，enforce 带重试打回。"""
    rules: tuple[Rule, ...]
    name: str = "gate"

    def __post_init__(self) -> None:
        if not self.rules:
            raise ValueError("Gate 至少需要一条规则")

    @classmethod
    def from_file(cls, path) -> "Gate":
        """从 JSON 配置文件加载门（热加载的基础）。"""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        gate = cls.from_dict(data)
        gate._source_path = Path(path)
        return gate

    def reload(self) -> "Gate":
        """热加载：重新读源配置文件，返回新门实例（旧实例不变）。"""
        source = getattr(self, "_source_path", None)
        if source is None:
            raise ValueError("该 Gate 不是从文件加载的，无法热加载")
        return type(self).from_file(source)

    @classmethod
    def compose(cls, gates: list["Gate"], name: str = "composed") -> "Gate":
        """组合多道门：规则并集，任一门拦截即整体拦截。"""
        if not gates:
            raise ValueError("compose 至少需要一道门")
        rules: list[Rule] = []
        for g in gates:
            rules.extend(g.rules)
        return cls(rules=tuple(rules), name=name)

    @classmethod
    def from_dict(cls, data: Mapping) -> "Gate":
        rules = []
        # extends：继承预设/父配置的规则，再叠加本配置规则
        for parent in data.get("extends", []):
            from . import presets as _presets
            rules.extend(_presets.get_preset(parent).rules)
        for item in data.get("rules", []):
            rules.append(Rule(kind=item["kind"], value=item["value"],
                              severity=item.get("severity", "hard"),
                              message=item.get("message", ""),
                              name=item.get("name", ""),
                              version=item.get("version", 1),
                              scope=item.get("scope", "output"),
                              backend=item.get("backend", "rule")))
        return cls(rules=tuple(rules), name=data.get("name", "gate"))

    def check(self, text: str, judge=None) -> GateResult:
        """按 backend 路由：rule 走确定性求值，model 走模型后端（judge 可注入）。"""
        violations, warnings = [], []
        for rule in self.rules:
            if rule.backend == "model":
                from .model_backend import evaluate_model_rule
                verdict = evaluate_model_rule(text, rule, judge=judge)
                if not verdict.passed:
                    v = Violation(rule=rule, detail=verdict.message or _detail(rule, text))
                    (violations if rule.severity == "hard" else warnings).append(v)
                continue
            if not rule.check(text):
                v = Violation(rule=rule, detail=_detail(rule, text))
                (violations if rule.severity == "hard" else warnings).append(v)
        return GateResult(passed=not violations, violations=violations, warnings=warnings)

    def enforce(self, generate: Callable[[list[str]], str], max_attempts: int = 3) -> dict:
        """打回重写循环：generate(feedback) 每次收到上一轮的违规反馈。

        返回 {passed, text, attempts, history}；达上限仍不过则 passed=False。
        """
        if max_attempts < 1:
            raise ValueError("max_attempts 至少为 1")
        history: list[dict] = []
        feedback: list[str] = []
        text = ""
        result = GateResult(passed=False)
        for attempt in range(1, max_attempts + 1):
            text = generate(list(feedback))
            result = self.check(text)
            history.append({"attempt": attempt, "passed": result.passed,
                            "violations": [v.to_dict() for v in result.violations]})
            if result.passed:
                return {"passed": True, "text": text, "attempts": attempt, "history": history}
            feedback = [f"[{v.rule.label}] {v.rule.message or v.detail}"
                        for v in result.violations]
        return {"passed": False, "text": text, "attempts": max_attempts, "history": history}


def _detail(rule: Rule, text: str) -> str:
    if rule.kind == "contains":
        return f"未包含必需内容：{rule.value!r}"
    if rule.kind == "not_contains":
        return f"包含禁止内容：{rule.value!r}"
    if rule.kind == "regex":
        return f"未匹配正则：{rule.value}"
    if rule.kind == "regex_not":
        return f"命中禁止正则：{rule.value}"
    if rule.kind == "min_length":
        return f"长度 {len(text)} < 最小 {rule.value}"
    if rule.kind == "max_length":
        return f"长度 {len(text)} > 最大 {rule.value}"
    if rule.kind == "min_count":
        return f"{rule.value[0]!r} 出现 {text.count(rule.value[0])} 次 < 要求 {rule.value[1]} 次"
    if rule.kind == "max_complexity":
        from .complexity import is_too_complex
        _, reasons = is_too_complex(text, **rule.value)
        return "复杂度超限：" + "；".join(reasons)
    return f"未满足规则：{rule.label}"
