# gatekeeper 调研结论（2026-12-31，蜂巢三路并行）

调研方式：GitHub API / PyPI / npm / 官方文档直查（web_search 当时 401，结论均标注来源）。
三路：GitHub 同类项目、生态护栏产品、个性化与插件形态。

## 结论：不是重复造轮子

生态里已有成熟的护栏，但都不是 gatekeeper 的形态：

| 项目 | 定位 | 与 gatekeeper 的差距 |
|---|---|---|
| NeMo Guardrails（7.9k star） | 企业级可编程护栏 | 需模型后端 + Colang + 重依赖 |
| Guardrails AI（7.7k star） | 输出校验 + reask 重写 | 偏企业风险分类，重依赖，生态动荡 |
| Llama Guard / ShieldGemma | 本地小模型安全分类 | 只判安全类别，不判个人风格；需下载数 GB 权重 |
| LiteLLM / Portkey | AI 网关护栏 | 云端网关，拦截/脱敏，非个人本地门 |
| textlint / humanizer-lint | 写作风格 lint | 只报告问题，不拦截、不打回重写 |
| Presidio | PII 检测脱敏 | 安全语义层，与个人口味无关 |

**四项同时满足的组合未发现**：个人标准 + 本地运行 + 纯标准库零依赖 + 输入门/输出门双门 + 带反馈打回重写 + 规则即 JSON 配置。

## 差异化（护城河）

1. **个人标准而非安全标准**：现有护栏围着安全/合规/PII 转；“必须带喵、至少两次”“禁空话套话、须含可量化数字”这类个人口味门，无开源项目对口。
2. **零依赖 + 毫秒级**：所有竞品或需模型/GPU，或需 Python/Node 依赖栈；gatekeeper 不需联网、不需模型。
3. **双门一体 + 打回重写闭环**：输入门先挡庞大/复杂内容 + 输出门不合格带反馈重写。
4. **规则即配置、预设化**：JSON 一换就是另一道门。

## 形态决策

- **主形态：库 + CLI**（已实现）。评测岗工作流是批量、脚本化、可复现——CLI 退出码与 Python API 天然契合。
- **插件（VS Code）只做 v0.3 展示层**，不做核心。
- **不做小模型守门人**：Llama Guard / ShieldGemma 与“零依赖、毫秒级、个人口味”定位冲突；模型层留作可选后端插口。

## 未来 5–10 年接口预留（不写代码，先定）

1. **规则版本化**：JSON 加 `version` 字段；规则级加 `scope`（input/output/both）、`backend`（regex/model/remote）、`params`——声明式规则与执行后端分离（参考 NeMo 的 YAML + Colang 分层）。
2. **门插件协议**：把 `Gate` 抽象为可注册检查器（输入文本 → `Verdict(pass, severity, message, evidence)`），内置规则与第三方插件同一入口；预留 `register_rule(kind, fn)` 扩展点。
3. **模型后端插口**：规则表达不了语义时（如“语气是否傲慢”），规则文件声明 `backend: model`，本地经 Ollama/vLLM 调用，输出仍归一为同一 `Verdict`。
4. **与 medverify 松耦合**：统一判定结果 schema（`{stage, verdict, rule_id, message, evidence}`）；medverify 输出 JSON，gatekeeper 消费 JSON；反之亦然。拼成“事实门 + 风格门”双层评测流水线。
5. **审计日志**：每次判定写结构化事件（时间、规则版本、输入哈希、判定、尝试次数）——医疗评测场景最看重的可追溯性。

## 风险边界

gatekeeper 是词法级规则（字符串/正则/长度/复杂度），不做语义、事实、PII 与提示注入判定。
事实可信交给 medverify，安全语义外接 Presidio / 小分类模型，不继续堆规则。
