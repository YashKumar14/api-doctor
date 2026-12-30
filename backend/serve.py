"""Bind the sole HTTP listener before permanently denying new IP sockets."""

import socket
from collections.abc import Callable

import uvicorn
from isolation import restrict, verify


def main(preflight: Callable[[], None] | None = None) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("0.0.0.0", 8000))
        listener.listen()
        restrict()
        verify()
        if preflight is not None:
            preflight()
        config = uvicorn.Config("api:app", access_log=False, proxy_headers=False)
        uvicorn.Server(config).run(sockets=[listener])


if __name__ == "__main__":
    main()
