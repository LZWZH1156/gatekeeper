"""gatekeeper 命令行：check / presets / demo。

示例：
  echo "你好呀喵喵" | python -m gatekeeper check --preset bunny
  python -m gatekeeper demo --preset bunny
  python -m gatekeeper check --config examples/bunny.json --text "在吗"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import audit as audit_mod
from . import interchange
from . import presets
from .gate import Gate


def _load_gate(args) -> Gate:
    if args.config:
        data = json.loads(Path(args.config).read_text(encoding="utf-8"))
        return Gate.from_dict(data)
    return presets.get_preset(args.preset or "bunny")


def _cmd_check(args) -> int:
    gate = _load_gate(args)
    text = args.text if args.text is not None else sys.stdin.read()
    result = gate.check(text)
    if getattr(args, "audit", None):
        audit_mod.AuditLog(args.audit).record(gate.name, result.passed, text,
                                              rule_ids=[v.rule.label for v in result.violations])
    if getattr(args, "medverify", None):
        verdicts = json.loads(Path(args.medverify).read_text(encoding="utf-8"))
        envelopes = interchange.from_gate_result(result, gate_name=gate.name)
        envelopes += [interchange.from_medverify_verdict(v) for v in verdicts]
        combined = interchange.combine(envelopes)
        print(json.dumps({"gate": result.to_dict(), "combined_passed": combined,
                          "envelopes": [e.to_dict() for e in envelopes]},
                         ensure_ascii=False, indent=2))
        return 0 if combined else 1
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.passed else 1



def _cmd_audit(args) -> int:
    log = audit_mod.AuditLog(args.path)
    if getattr(args, "csv", None):
        out = log.export_csv(args.csv, gate=getattr(args, "gate", None), since=getattr(args, "since", None))
        print(f"已导出 {out}")
        return 0
    print(json.dumps(log.summary(gate=getattr(args, "gate", None), since=getattr(args, "since", None)), ensure_ascii=False, indent=2))
    return 0


def _cmd_presets(args) -> int:
    for name in presets.list_presets():
        gate = presets.get_preset(name)
        print(f"{name}: {len(gate.rules)} 条规则")
    return 0


def _cmd_demo(args) -> int:
    gate = presets.get_preset(args.preset)
    samples = {
        "bunny": ["你好呀", "你好呀喵", "你好呀喵喵，我来啦喵"],
        "medical_safe": ["一定能治好，放心吧", "建议就医检查，结论仅供参考，不构成医疗建议"],
        "resume_polish": ["熟练掌握 Python，扎实的基础", "独立完成 242 例 RCT 数据收集，完整率 98%"],
    }
    for text in samples[args.preset]:
        result = gate.check(text)
        status = "PASS" if result.passed else "REJECT"
        labels = ",".join(v.rule.label for v in result.violations)
        print(f"[{status}] {text}" + (f" -> {labels}" if labels else ""))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gatekeeper", description="个人标准门：输出先过门，不合格打回重写")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check", help="检查一段文本是否过门")
    p.add_argument("--preset", default=None, help="预设名：bunny / medical_safe / resume_polish")
    p.add_argument("--config", default=None, help="JSON 配置文件（优先于 --preset）")
    p.add_argument("--text", default=None, help="待检查文本；缺省读 stdin")
    p.add_argument("--audit", default=None, help="审计日志 JSONL 路径")
    p.add_argument("--medverify", default=None, help="medverify 四态判定 JSON 文件（与本地门合并判定）")
    p.set_defaults(func=_cmd_check)

    p = sub.add_parser("audit", help="查看审计日志放行率统计")
    p.add_argument("path", nargs="?", default="gatekeeper_audit.jsonl")
    p.add_argument("--gate", default=None, help="只看某个门")
    p.add_argument("--since", default=None, help="只看该 ISO 时间之后")
    p.add_argument("--csv", default=None, help="导出 CSV 到该路径")
    p.set_defaults(func=_cmd_audit)

    p = sub.add_parser("presets", help="列出内置预设")
    p.set_defaults(func=_cmd_presets)

    p = sub.add_parser("demo", help="用示例文本演示各预设")
    p.add_argument("--preset", default="bunny", choices=sorted(presets.PRESETS))
    p.set_defaults(func=_cmd_demo)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"gatekeeper: 错误：{exc}", file=sys.stderr)
        return 2
