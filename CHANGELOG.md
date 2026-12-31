## [0.6.0] - 2026-12-31

- **规则组合与继承**：Gate.compose 合并多道门；配置支持 extends 继承预设规则。
- **双向联动示例**：examples/linked_pipeline.py 演示事实门（medverify 四态判定 JSON）+ 风格门合并判定。
- **文档站脚手架**：docs-site/ 静态首页 + GitHub Pages 发布工作流。
- 版本升至 0.6.0，测试增至 36 个（全部通过）。

## [0.5.0] - 2026-12-31

- **PyPI 发布准备**：pyproject 元数据完善（readme / classifiers / URLs / license 表达式），`python -m build` + `twine check` 全部通过。
- **审计导出**：`AuditLog.filter` / `export_csv`；`audit` 子命令支持 `--gate`、`--since`、`--csv`。
- **配置监听自动重载**：`watch.GateWatcher` 轮询 mtime，配置变更自动 reload。
- 版本升至 0.5.0，测试增至 33 个（全部通过）。

## [0.4.0] - 2026-12-31

- **审计接进 CLI**：`check --audit <path>` 记录判定事件；新增 `audit` 子命令查看放行率统计。
- **规则热加载**：`Gate.from_file()` + `reload()`，配置变更后无需重启进程。
- **medverify JSON 联动**：`check --medverify <json>` 读取四态判定并与本地门合并判定。
- 版本升至 0.4.0，测试增至 30 个（全部通过）。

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
