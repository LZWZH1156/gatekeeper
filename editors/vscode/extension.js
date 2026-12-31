// Gatekeeper VS Code 展示层：调用本地 gatekeeper CLI 检查当前编辑器文本。
// 核心逻辑在 Python 库里，本扩展只做“展示”：读文本 -> 调 CLI -> 显示结果。
const vscode = require("vscode");
const { execFile } = require("child_process");

function activate(context) {
  const disposable = vscode.commands.registerCommand("gatekeeper.check", () => {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      vscode.window.showWarningMessage("Gatekeeper: 没有打开的编辑器。");
      return;
    }
    const config = vscode.workspace.getConfiguration("gatekeeper");
    const preset = config.get("preset", "bunny");
    const python = config.get("python", "python");
    const text = editor.document.getText();
    execFile(python, ["-m", "gatekeeper", "check", "--preset", preset, "--text", text],
      (error, stdout) => {
        if (error && error.code !== 0 && error.code !== 1) {
          vscode.window.showErrorMessage(`Gatekeeper 运行失败：${error.message}`);
          return;
        }
        try {
          const result = JSON.parse(stdout);
          if (result.passed) {
            vscode.window.showInformationMessage("Gatekeeper: PASS，符合你的标准。");
          } else {
            const labels = result.violations.map((v) => v.rule).join(", ");
            vscode.window.showWarningMessage(`Gatekeeper: REJECT — ${labels}`);
          }
        } catch (e) {
          vscode.window.showErrorMessage(`Gatekeeper 输出解析失败：${e.message}`);
        }
      });
  });
  context.subscriptions.push(disposable);
}

function deactivate() {}

module.exports = { activate, deactivate };
