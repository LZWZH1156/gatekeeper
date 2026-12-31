# PyPI 发布一键脚本：你只需填一次 token（或用浏览器确认）。
#
# 方式 A（推荐，零粘贴）：先在 https://pypi.org/manage/account/token/ 生成 API token，
#   作用域选 Project: gatekeeper；然后运行：
#     $env:TWINE_PASSWORD = "pypi-xxxxxxxx"
#     .\scripts\publish-pypi.ps1
# 方式 B：不设环境变量，脚本会交互式提示输入 token（粘贴一次即可）。

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not $env:TWINE_USERNAME) { $env:TWINE_USERNAME = "__token__" }
if (-not $env:TWINE_PASSWORD) {
    $env:TWINE_PASSWORD = Read-Host "请输入 PyPI API Token（以 pypi- 开头）" -AsSecureString | ConvertFrom-SecureString -AsPlainText
}

python -m build
python -m twine check dist\*
python -m twine upload dist\*
Write-Host "发布完成：https://pypi.org/project/gatekeeper/"
