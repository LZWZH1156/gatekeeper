"""复杂度度量：本地小筛子的“太长、太复杂、太庞大”判定。

纯标准库启发式指标，不需要模型、不需要联网：
  - 长度（字符数 / 词数）
  - 句子数与平均句长
  - 专有名词密度（英文大写词占比）
  - 嵌套深度（括号 / 缩进层级）
输入太复杂时，先在本地挡住，不必把庞大内容送进云端模型。
"""
from __future__ import annotations

import re


def _split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"[。！？.!?\n]+", text) if s.strip()]


def _max_nesting(text: str) -> int:
    depth = max_depth = 0
    pairs = {"(": ")", "[": "]", "{": "}"}
    for ch in text:
        if ch in pairs:
            depth += 1
            max_depth = max(max_depth, depth)
        elif ch in pairs.values():
            depth = max(0, depth - 1)
    return max_depth


def measure_complexity(text: str) -> dict:
    """返回可解释的复杂度指标字典。"""
    sentences = _split_sentences(text)
    tokens = re.findall(r"[A-Za-z0-9_]+", text)
    proper = [t for t in tokens if t[:1].isupper() and len(t) > 1]
    indent_levels = 0
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped and line != stripped:
            indent_levels = max(indent_levels, len(line) - len(stripped))
    return {
        "chars": len(text),
        "sentences": len(sentences),
        "avg_sentence_len": (len(text) / len(sentences)) if sentences else 0.0,
        "words": len(tokens),
        "proper_noun_ratio": (len(proper) / len(tokens)) if tokens else 0.0,
        "nesting_depth": _max_nesting(text),
        "indent_max": indent_levels,
    }


def is_too_complex(text: str, *, max_chars: int = 2000, max_sentences: int = 12,
                   max_avg_sentence_len: float = 80.0, max_nesting: int = 3) -> tuple[bool, list[str]]:
    """返回 (是否过复杂, 触发原因列表)。任一指标超限即判定过复杂。"""
    m = measure_complexity(text)
    reasons = []
    if m["chars"] > max_chars:
        reasons.append(f"长度 {m['chars']} > 上限 {max_chars}")
    if m["sentences"] > max_sentences:
        reasons.append(f"句子数 {m['sentences']} > 上限 {max_sentences}")
    if m["avg_sentence_len"] > max_avg_sentence_len:
        reasons.append(f"平均句长 {m['avg_sentence_len']:.1f} > 上限 {max_avg_sentence_len}")
    if m["nesting_depth"] > max_nesting:
        reasons.append(f"嵌套深度 {m['nesting_depth']} > 上限 {max_nesting}")
    return bool(reasons), reasons
