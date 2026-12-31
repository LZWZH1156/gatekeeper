"""审计日志：每次判定写一条结构化事件，可追溯、可复盘。

事件字段：ts、gate、rule_id、severity、passed、input_hash、attempts、backend。
默认写到 ./gatekeeper_audit.jsonl（JSON Lines，追加写），不联网。
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


class AuditLog:
    """追加写 JSONL 审计日志。"""

    def __init__(self, path: str | Path = "gatekeeper_audit.jsonl") -> None:
        self.path = Path(path)

    def record(self, gate_name: str, passed: bool, text: str = "",
               attempts: int = 1, rule_ids: list[str] | None = None,
               backend: str = "rule") -> dict:
        event = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "gate": gate_name,
            "passed": passed,
            "attempts": attempts,
            "rule_ids": rule_ids or [],
            "backend": backend,
            "input_hash": _sha256(text) if text else "",
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event

    def read_all(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def filter(self, gate: str | None = None, since: str | None = None) -> list[dict]:
        """按门名与时间（ISO 字符串前缀）过滤事件。"""
        events = self.read_all()
        if gate:
            events = [e for e in events if e.get("gate") == gate]
        if since:
            events = [e for e in events if str(e.get("ts", "")) >= since]
        return events

    def export_csv(self, path, gate: str | None = None, since: str | None = None) -> Path:
        """导出审计事件为 CSV（字段：ts, gate, passed, attempts, rule_ids, backend, input_hash）。"""
        events = self.filter(gate=gate, since=since)
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=["ts", "gate", "passed", "attempts", "rule_ids", "backend", "input_hash"])
            writer.writeheader()
            for e in events:
                writer.writerow({k: e.get(k, "") for k in writer.fieldnames})
        return out

    def summary(self, gate: str | None = None, since: str | None = None) -> dict:
        events = self.filter(gate=gate, since=since)
        if not events:
            return {"n": 0, "pass_rate": 0.0, "by_gate": {}}
        by_gate: dict[str, list[bool]] = {}
        for e in events:
            by_gate.setdefault(e.get("gate", "?"), []).append(bool(e.get("passed")))
        return {"n": len(events),
                "pass_rate": sum(bool(e.get("passed")) for e in events) / len(events),
                "by_gate": {k: {"n": len(v), "pass_rate": sum(v) / len(v)} for k, v in sorted(by_gate.items())}}
