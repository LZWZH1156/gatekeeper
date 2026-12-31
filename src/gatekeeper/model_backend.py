"""模型后端插口：规则表达不了语义时，才交给本地小模型判。

设计原则：
  - 规则默认走确定性后端（rule），毫秒级、零下载；
  - 只有规则显式声明 backend="model" 才调用本地小模型（Ollama / vLLM 等）；
  - 模型不可用时 fail-closed：按规则严重度拦截，不静默放行；
  - judge 可注入：测试用 fake judge，生产用本地 HTTP 客户端。
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable, Mapping

from .plugins import Verdict

# judge 签名：(text, params) -> Verdict
JudgeFn = Callable[[str, Mapping], Verdict]


@dataclass
class ModelJudge:
    """本地模型判定适配器：把 HTTP 响应归一为 Verdict。"""
    base_url: str = "http://127.0.0.1:11434"
    model: str = "llama-guard3:1b"
    timeout: float = 10.0

    def __call__(self, text: str, params: Mapping) -> Verdict:
        prompt = params.get("prompt", "这段文本是否符合要求？只回答 yes 或 no。")
        payload = {"model": self.model, "prompt": f"{prompt}\n\n文本：{text}",
                   "stream": False}
        req = urllib.request.Request(self.base_url.rstrip("/") + "/api/generate",
                                      data=json.dumps(payload).encode("utf-8"),
                                      headers={"Content-Type": "application/json"},
                                      method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            return Verdict(passed=False, severity="hard", rule_id="model_unavailable",
                           message="模型后端不可用，fail-closed 拦截",
                           evidence={"backend": "model", "model": self.model})
        answer = str(data.get("response", "")).strip().lower()
        passed = answer.startswith("yes")
        return Verdict(passed=passed, severity="hard", rule_id="model_judge",
                       message="" if passed else "模型判定不合规",
                       evidence={"backend": "model", "model": self.model, "answer": answer})


def evaluate_model_rule(text: str, rule, judge: JudgeFn | None = None) -> Verdict:
    """对一条 backend=model 的规则做判定；judge 缺失时 fail-closed。"""
    if judge is None:
        return Verdict(passed=False, severity=rule.severity, rule_id=rule.label,
                       message="未配置模型后端，fail-closed 拦截",
                       evidence={"backend": "model", "judge": None})
    params = rule.value if isinstance(rule.value, dict) else {"prompt": str(rule.value)}
    try:
        verdict = judge(text, params)
    except Exception as exc:  # 模型后端异常同样 fail-closed
        return Verdict(passed=False, severity=rule.severity, rule_id=rule.label,
                       message=f"模型后端异常：{exc}",
                       evidence={"backend": "model", "error": str(exc)})
    return Verdict(passed=verdict.passed, severity=rule.severity,
                   rule_id=rule.label, message=verdict.message or rule.message,
                   evidence={**verdict.evidence, "backend": "model"})
