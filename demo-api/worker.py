import asyncio
import os
from pathlib import Path
from uuid import uuid4

from fixture import execute
from isolation import restrict
from isolation import verify as verify_sockets
from protocol import Job, Ready, read, write
from settings import settings

SOCKET = Path("/slot/worker.sock")
BOOT = uuid4()


def verify():
    if os.getuid() != 10001 or set(os.listdir("/sys/class/net")) != {"lo"}:
        raise RuntimeError("unexpected identity or network")
    verify_sockets()


async def serve(reader, writer):
    try:
        async with asyncio.timeout(settings.execution_seconds):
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
