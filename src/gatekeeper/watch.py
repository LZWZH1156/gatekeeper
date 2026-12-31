"""配置监听：轮询 mtime，配置文件变更后自动重载门。

纯标准库轮询实现（不依赖 watchdog），适合本地个人使用：
  - 每次 poll() 检查源文件 mtime，变化则 reload 并记录事件；
  - 可选回调 on_reload(gate)，用于把新门交给服务/流水线。
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from .gate import Gate


class GateWatcher:
    """监听单个配置文件的门（热加载）。"""

    def __init__(self, path, on_reload: Callable[[Gate], None] | None = None) -> None:
        self.path = Path(path)
        self.on_reload = on_reload
        self.gate = Gate.from_file(self.path)
        self._mtime = self.path.stat().st_mtime_ns
        self.reload_count = 0

    def poll(self) -> Gate | None:
        """文件变化则重载并返回新门；未变化返回 None。"""
        try:
            mtime = self.path.stat().st_mtime_ns
        except FileNotFoundError:
            return None
        if mtime == self._mtime:
            return None
        self._mtime = mtime
        self.gate = self.gate.reload()
        self.reload_count += 1
        if self.on_reload:
            self.on_reload(self.gate)
        return self.gate

    def watch_once(self, interval: float = 1.0, max_polls: int = 10) -> Gate | None:
        """阻塞轮询 max_polls 次（演示/脚本用）；命中一次即返回新门。"""
        import time
        for _ in range(max_polls):
            result = self.poll()
            if result is not None:
                return result
            time.sleep(interval)
        return None
