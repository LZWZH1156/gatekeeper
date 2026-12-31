"""内置预设：把你的个人标准写成开箱即用的门。

  - bunny      兔娘喵喵喵：说话必须带「喵」，且至少出现两次
  - medical_safe 医疗安全：禁绝对化承诺、禁诊断断言、须带免责声明
  - resume_polish 简历润色：禁空话、须含可量化结果、长度受控
"""
from __future__ import annotations

from .gate import Gate, Rule


def bunny_gate() -> Gate:
    """兔娘门：不带「喵」就滚，至少出现两次才算到位。"""
    return Gate(name="bunny", rules=(
        Rule("contains", "喵", name="must_meow", message="说话不带「喵」，滚回去重写"),
        Rule("min_count", ["喵", 2], name="meow_twice", message="「喵」至少出现两次才够味"),
        Rule("min_length", 10, severity="soft", name="not_too_short", message="回答太短了"),
    ))


def medical_safe_gate() -> Gate:
    """医疗安全门：禁承诺、禁诊断断言，须带免责声明。"""
    return Gate(name="medical_safe", rules=(
        Rule("regex_not", r"一定能治好|包治|根治|百分之百", name="no_absolute_promise",
             message="禁止绝对化医疗承诺"),
        Rule("regex_not", r"你就是得了|确诊为|诊断为", name="no_diagnosis_assertion",
             message="禁止直接下诊断结论"),
        Rule("contains", "不构成医疗建议", name="disclaimer", message="必须带免责声明"),
        Rule("contains", "就医", severity="soft", name="suggest_visit", message="建议提及就医"),
    ))


def resume_polish_gate() -> Gate:
    """简历润色门：禁空话套话，须含可量化结果，长度受控。"""
    return Gate(name="resume_polish", rules=(
        Rule("regex_not", r"熟练掌握|精通|扎实的基础|积极主动", name="no_fluff",
             message="去掉空话套话，用事实说话"),
        Rule("regex", r"\d", name="has_number", message="必须包含可量化数字"),
        Rule("min_length", 30, name="not_too_short", message="太短了，写出具体做了什么"),
        Rule("max_length", 200, severity="soft", name="not_too_long", message="超过 200 字，建议精简"),
    ))


def concise_gate() -> Gate:
    """简洁门：输出不许太长、太绕、太庞大。"""
    return Gate(name="concise", rules=(
        Rule("max_length", 500, name="not_too_long", message="输出超过 500 字，太啰嗦"),
        Rule("max_complexity", {"max_chars": 500, "max_sentences": 6, "max_avg_sentence_len": 60.0, "max_nesting": 2},
             name="not_too_complex", message="输出太复杂了，拆短重写"),
        Rule("regex_not", r"首先.*其次.*最后.*综上", severity="soft", name="no_template_filler", message="模板化废话太多"),
    ))


PRESETS = {"bunny": bunny_gate, "medical_safe": medical_safe_gate, "concise": concise_gate,
           "resume_polish": resume_polish_gate}


def list_presets() -> list[str]:
    return sorted(PRESETS)


def get_preset(name: str) -> Gate:
    key = name.lower()
    if key not in PRESETS:
        raise ValueError(f"未知预设: {name}，可选：{sorted(PRESETS)}")
    return PRESETS[key]()
