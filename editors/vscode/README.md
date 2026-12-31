# Gatekeeper VS Code 展示层

只做展示：读当前编辑器文本，调用本地 `gatekeeper` CLI 检查，显示 PASS / REJECT。
核心规则引擎在 Python 库里，本扩展不包含判定逻辑。

## 使用

1. 先安装 Python 库：`pip install -e .`（在仓库根目录）。
2. 在 VS Code 里打开本目录，用 “Run Extension” 调试，或打包成 `.vsix` 安装。
3. 命令面板执行 `Gatekeeper: 检查当前文本过门`。

配置：`gatekeeper.preset`（默认 bunny）、`gatekeeper.python`（默认 python）。
