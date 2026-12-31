"""gatekeeper: 个人标准门——输出先过门，不合格打回重写。

纯标准库实现。规则引擎 + 预设（兔娘/医疗安全/简历润色）+ 打回重写循环。
"""
from . import complexity, gate, pipeline, presets
from .gate import Gate, GateResult, Rule, Violation

__version__ = "0.1.0"
__all__ = ["gate", "presets", "complexity", "pipeline", "Gate", "GateResult", "Rule", "Violation", "__version__"]
