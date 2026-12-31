import asyncio
import os
import stat
import time
from collections import deque
from pathlib import Path
from typing import Any
from uuid import UUID

from protocol import exchange
from settings import WINDOW_SECONDS, Settings, settings

SLOTS = (Path("/a/worker.sock"), Path("/b/worker.sock"))
GATE = Path("/tmp/verified-boots")


async def probe():
    boots = []
    for path in SLOTS:
        info = path.lstat()
        if (
            not stat.S_ISSOCK(info.st_mode)
            or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_uid != os.getuid()
            or info.st_uid != 10001
        ):
            raise PermissionError
        boots.append(str((await exchange(path, "probe")).boot))
    if len(set(boots)) != 2:
        raise ValueError
    return ",".join(boots)


async def ready() -> bool:
    try:
        async with asyncio.timeout(settings.probe_ms / 1000):
            return GATE.read_text() == await probe()
    except (OSError, ValueError, EOFError, AttributeError):
        return False


class Pool:
    def __init__(self, config: Settings = settings) -> None:
        self.config = config
        self.free = set(SLOTS)
        self.starts: deque[float] = deque()

    def reserve(self) -> Path | None:
        now = time.monotonic()
        while self.starts and self.starts[0] <= now - WINDOW_SECONDS:
            self.starts.popleft()
        if not self.free or len(self.starts) >= self.config.runs_per_minute:
            return None
        self.starts.append(now)
        return self.free.pop()

    async def dispatch(self, slot: Path) -> dict[str, Any]:
        start = time.monotonic_ns()
        try:
            async with asyncio.timeout(self.config.execution_seconds):
                boot = UUID(GATE.read_text().split(",")[SLOTS.index(slot)])
                reply = await exchange(slot, "item1", boot)
            result = {
                "status": reply.status,
                "safeBody": reply.body,
                "verdict": "unchecked",
            }
        except (TimeoutError, OSError, EOFError, ValueError, IndexError) as exc:
            GATE.unlink(missing_ok=True)
            result = {
                "status": None,
                "verdict": "error",
                "error": "timeout" if isinstance(exc, TimeoutError) else "transport",
            }
        finally:
            self.free.add(slot)
        return dict(result, elapsed_us=(time.monotonic_ns() - start + 999) // 1000)


if __name__ == "__main__":

    async def check():
        print(await asyncio.wait_for(probe(), 3))

    asyncio.run(check())
