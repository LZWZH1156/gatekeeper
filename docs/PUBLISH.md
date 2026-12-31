# 发布清单（给一只手的操作版）

## 1. GitHub Pages（已完成，无需操作）

- 已通过 API 开启（build_type: workflow）。
- 部署已成功：https://lzwzh1156.github.io/gatekeeper/
- 以后推送 docs-site/ 改动会自动重新部署。

## 2. PyPI（你只需点一次 / 填一次）

### 第 1 步：生成 token（浏览器，约 30 秒）
1. 打开 https://pypi.org/manage/account/token/
2. 点 **Add API token**，Name 填 `gatekeeper`，Scope 选 **Project: gatekeeper**（若项目尚未创建，先选 **Entire account**）。
3. 复制以 `pypi-` 开头的 token（只显示一次）。

### 第 2 步：上传（一行命令）
```powershell
cd D:\DSH\gatekeeper
$env:TWINE_PASSWORD = "pypi-你刚才复制的token"
.\scripts\publish-pypi.ps1
```
脚本会自动：构建 -> twine check -> 上传。完成后访问 https://pypi.org/project/gatekeeper/ 验证。

> 不想碰 token？把 token 发给我，我来跑上传命令（用完请尽快在 PyPI 后台撤销该 token）。
