import errno
import socket

import pyseccomp as seccomp


def restrict() -> None:
    policy = seccomp.SyscallFilter(defaction=seccomp.ALLOW)
    for syscall in ("socket", "socketpair"):
        policy.add_rule(
            seccomp.ERRNO(errno.EPERM),
            syscall,
            seccomp.Arg(0, seccomp.NE, socket.AF_UNIX),
        )
    policy.load()


def verify() -> None:
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            with socket.socket(family):
                raise RuntimeError("IP socket permitted")
        except PermissionError as exc:
            if exc.errno != errno.EPERM:
                raise
