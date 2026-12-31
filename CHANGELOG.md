## [0.3.0] - 2026-12-31

- **模型后端插口**：ackend=model 规则经可注入 judge 判定，模型不可用时 fail-closed；本地 HTTP 客户端（stdlib urllib，Ollama 兼容）。
- **统一判定 schema**：interchange.VerdictEnvelope 互转 gatekeeper / medverify 判定，双层流水线 combine。
- **VS Code 展示层脚手架**：editors/vscode，调用本地 CLI 检查当前文本。
- 版本升至 0.3.0，测试增至 27 个（全部通过）。

# Changelog

## [0.2.0] - 2026-12-31

- **框架骨架**：规则版本化（`version` / `scope` / `backend` 字段）；
  门插件协议（`plugins.register_rule` + 统一 `Verdict`）；审计日志（`audit.AuditLog` JSONL）。
- 第一性原理文档 `docs/FIRST_PRINCIPLES.md` 与调研结论 `docs/RESEARCH.md`。
- 版本升至 0.2.0，测试增至 21 个（全部通过）。

## [0.1.0] - 2026-12-31

- 首个公开版本：双门流水线（输入门挡太长太复杂、输出门打回重写）、
  规则引擎、复杂度小筛子、4 个预设、CLI。
