"""Optional deployment verifies storage before starting the memory-only B1 API."""

import asyncio

from serve import main

from .check import main as check


def preflight() -> None:
    asyncio.run(check())


if __name__ == "__main__":
    main(preflight)
