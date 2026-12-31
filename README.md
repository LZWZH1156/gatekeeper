# gatekeeper — 个人标准门

> **Your own gate. Every AI output must pass your rules first.**
> 本地小筛子：输入先过门（太长、太复杂直接挡住），输出再过门（不合格打回重写）。

## 为什么做这个

AI 输出常常“看起来对、其实不符合你的规矩”：

- 你说要带「喵」，它不带；
- 你说要简洁，它给你写三千字；
- 你说不能下诊断，它直接给你下结论。

`gatekeeper` 把你的标准写成规则，放在本地：**任何 AI 的输入/输出都要先过你的门**，
过不了就打回重写，本地处理不过来的庞大内容根本进不来。

## 快速开始

```bash
pip install -e .
python -m gatekeeper presets
python -m gatekeeper demo --preset bunny
python -m gatekeeper check --preset bunny --text "你好呀喵喵，我来啦喵"   # PASS
python -m gatekeeper check --preset bunny --text "你好呀"               # REJECT，退出码 1
```

## 双门流水线

```python
from gatekeeper import presets
from gatekeeper.pipeline import Pipeline

pipe = Pipeline(output_gate=presets.bunny_gate(), max_chars=2000, max_attempts=3)

def fake_ai(prompt, feedback):
    # 第一次不带喵，收到反馈后重写
    return "你好" if not feedback else "你好呀喵喵，我来啦喵"

out = pipe.run("在吗", fake_ai)
# 输入太长/太复杂 -> stage="input"，直接拒绝，不送云端
# 输出不带喵 -> 带反馈重写，直到过门或达上限
print(out.accepted, out.attempts, out.text)
```

## 规则类型

| 规则 | 含义 |
|---|---|
| `contains` | 必须包含某字符串（说话不带「喵」就滚） |
| `not_contains` | 不得包含某字符串 |
| `regex` / `regex_not` | 正则必须 / 不得匹配 |
| `min_length` / `max_length` | 长度上下限 |
| `min_count` | 某字符串至少出现 N 次 |
| `max_complexity` | 复杂度上限（长度、句子数、平均句长、嵌套深度） |

严重度：`hard` 拦截并触发重写，`soft` 只警告。

## 内置预设

| 预设 | 标准 |
|---|---|
| `bunny` | 兔娘喵喵喵：必须带「喵」，至少出现两次 |
| `concise` | 简洁门：不许太长、太绕、太庞大 |
| `medical_safe` | 医疗安全：禁绝对化承诺、禁诊断断言、须带免责声明 |
| `resume_polish` | 简历润色：禁空话套话、须含可量化数字 |

自定义规则用 JSON 写（见 `examples/bunny.json`），`--config` 加载。

## 设计：小、本地、个性化

- **小**：纯 Python 标准库，零依赖；规则求值是毫秒级字符串/正则匹配，
  不需要模型、不需要联网、不需要 GPU。
- **本地**：输入先过门，庞大内容在本地被挡住，不送云端处理。
- **个性化**：规则即配置。你的标准就是你的护城河——换一套 JSON 就是另一道门。

## 与 medverify 的关系

medverify 是“本地医学 AI 质检台”（逐句判定 SUPPORTED/CONTRADICTED 等）；
gatekeeper 是“个人标准门”（你的口味、你的规矩）。
两者正交互补：medverify 管事实可信，gatekeeper 管风格与合规。

## 路线图

- [x] v0.1：规则引擎、双门流水线、4 个预设、CLI
- [x] v0.2：规则版本化、门插件协议、审计日志、第一性原理文档
- [ ] v0.2：规则热加载、统计放行率、审计日志
- [ ] v0.3：与 medverify 联动（判定结果也过门）、VS Code / 编辑器插件

## 许可

MIT License。作者：王子浩（首都医科大学临床医学在读）。
