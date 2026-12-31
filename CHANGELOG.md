# Changelog

## [0.2.0] - 2026-12-31

- **框架骨架**：规则版本化（`version` / `scope` / `backend` 字段）；
  门插件协议（`plugins.register_rule` + 统一 `Verdict`）；审计日志（`audit.AuditLog` JSONL）。
- 第一性原理文档 `docs/FIRST_PRINCIPLES.md` 与调研结论 `docs/RESEARCH.md`。
- 版本升至 0.2.0，测试增至 21 个（全部通过）。

## [0.1.0] - 2026-12-31

- 首个公开版本：双门流水线（输入门挡太长太复杂、输出门打回重写）、
  规则引擎、复杂度小筛子、4 个预设、CLI。
