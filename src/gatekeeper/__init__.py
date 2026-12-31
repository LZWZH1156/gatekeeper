"""gatekeeper: 个人标准门——输出先过门，不合格打回重写。

纯标准库实现。规则引擎 + 预设（兔娘/医疗安全/简历润色）+ 打回重写循环。
"""
from . import audit, complexity, gate, interchange, model_backend, pipeline, plugins, presets, watch
from .gate import Gate, GateResult, Rule, Violation

__version__ = "0.6.0"
__all__ = ["gate", "presets", "complexity", "pipeline", "plugins", "audit", "interchange", "model_backend", "watch", "Gate", "GateResult", "Rule", "Violation", "__version__"]
