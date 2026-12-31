"""Run both loopback servers in the foreground with coordinated shutdown."""

import os
import signal
import socket
import subprocess
import sys
import time

from database.config import ROOT

PID = ROOT / ".cache/console.pid"


def stop() -> None:
    if not PID.exists():
        return
    pid = int(PID.read_text())
    command = subprocess.run(
        ["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True
    )
    if command.returncode == 0:
        if "-m scripts.console" not in command.stdout:
            raise SystemExit("PID belongs to a different process")
        os.kill(pid, signal.SIGTERM)
        for _ in range(100):
            if not PID.exists():
                return
            time.sleep(0.1)
        raise SystemExit("Console shutdown timed out")
    PID.unlink(missing_ok=True)


def serve() -> None:
    for port in (8173, 5173):
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                raise SystemExit(f"Port {port} in use")
    with PID.open("x") as f:
        f.write(str(os.getpid()))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    children: list[subprocess.Popen[bytes]] = []
    try:
        for command in ("api", "web"):
            children.append(subprocess.Popen(["make", command], start_new_session=True))
        while all(child.poll() is None for child in children):
            time.sleep(0.4)
        raise SystemExit("Server stopped unexpectedly")
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
                child.wait(timeout=6)
        PID.unlink(missing_ok=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["stop"]:
        stop()
    else:
        serve()
