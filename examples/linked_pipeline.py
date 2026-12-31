"""双向联动示例：事实门（medverify）+ 风格门（gatekeeper）。

运行：python examples/linked_pipeline.py

流程：AI 回答 -> 本地门（风格/合规）-> medverify 四态判定 JSON -> 合并总判定。
两边只共享 JSON 接口，不共享代码；任一层不过，整体打回。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from gatekeeper import interchange, presets


def main() -> None:
    here = Path(__file__).resolve().parent
    verdicts = json.loads((here / "medverify_verdicts.json").read_text(encoding="utf-8"))
    answer = "胰岛素应冷藏于 2-8°C，取出后可室温保存数日喵喵。"

    # 1) 风格门：本地确定性规则
    style_result = presets.bunny_gate().check(answer)
    envelopes = interchange.from_gate_result(style_result, gate_name="bunny")
    # 2) 事实门：medverify 的四态判定 JSON
    envelopes += [interchange.from_medverify_verdict(v) for v in verdicts]
    # 3) 合并总判定：任一层不过，整体打回
    print("风格门:", style_result.passed)
    for env in envelopes:
        print(" ", env.to_dict())
    print("合并判定:", interchange.combine(envelopes))


if __name__ == "__main__":
    main()
