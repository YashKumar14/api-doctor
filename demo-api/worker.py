import asyncio
import errno
import os
import socket
from pathlib import Path
from uuid import uuid4

import pyseccomp as seccomp
from fixture import execute
from protocol import Job, Ready, read, write

SOCKET = Path("/slot/worker.sock")
BOOT = uuid4()


def restrict():
    policy = seccomp.SyscallFilter(defaction=seccomp.ALLOW)
    for syscall in ("socket", "socketpair"):
        policy.add_rule(
            seccomp.ERRNO(errno.EPERM),
            syscall,
            seccomp.Arg(0, seccomp.NE, socket.AF_UNIX),
        )
    policy.load()


def verify():
    if os.getuid() != 10001 or set(os.listdir("/sys/class/net")) != {"lo"}:
        raise RuntimeError("unexpected identity or network")
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            with socket.socket(family):
                raise RuntimeError("IP socket permitted")
        except PermissionError as exc:
            if exc.errno != errno.EPERM:
                raise


async def serve(reader, writer):
    try:
        async with asyncio.timeout(5):
            job = await read(reader, Job)
            verify()
            if job.action == "probe":
                result = Ready(boot=BOOT, isolated=True)
            elif job.boot == BOOT:
                result = await execute()
            else:
                return
            await write(writer, result)
    except (ValueError, OSError, EOFError, RuntimeError):
        # No raw payloads in failure logs.
        return
    finally:
        writer.close()


async def main():
    restrict()
    verify()
    os.umask(0o177)
    SOCKET.unlink(missing_ok=True)
    server = await asyncio.start_unix_server(serve, path=SOCKET)
    await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
