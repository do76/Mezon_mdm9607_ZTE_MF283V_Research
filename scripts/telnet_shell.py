#!/usr/bin/env python3
"""Minimal telnet client for a BusyBox telnetd shell (no negotiation dancing).

Once the MF253V exposes telnetd (see docs/ROOT_ACCESS.md), this gives you a
scriptable root shell from any PC with Python 3:

    python3 telnet_shell.py 192.168.0.1 23 "id" "uname -a" "cat /proc/mtd"
    python3 telnet_shell.py 192.168.0.1 4444 "ps | head"      # the nc -ll service

It speaks just enough of the telnet protocol to strip IAC negotiation bytes
and prints each command's output. For interactive use just use a real telnet
client; this is for reproducible one-shot commands / small file pulls.
"""
import socket
import sys
import time


def clean(b: bytes) -> bytes:
    """Remove telnet IAC sequences and CRs."""
    out = bytearray()
    i = 0
    while i < len(b):
        c = b[i]
        if c == 0xFF:  # IAC cmd opt (rough skip; enough for busybox telnetd)
            i += 3
            continue
        if c == 0x0D:
            i += 1
            continue
        out.append(c)
        i += 1
    return bytes(out)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        print("usage: telnet_shell.py HOST PORT CMD [CMD...]")
        return 2
    host, port = sys.argv[1], int(sys.argv[2])
    cmds = sys.argv[3:] or ["id"]

    s = socket.create_connection((host, port), timeout=10)
    time.sleep(0.6)
    s.settimeout(2)
    try:
        s.recv(65536)  # banner / negotiation
    except socket.timeout:
        pass

    for cmd in cmds:
        s.sendall(cmd.encode() + b"\n")
        time.sleep(1.2)
        s.settimeout(2.0)
        buf = b""
        try:
            while True:
                d = s.recv(65536)
                if not d:
                    break
                buf += d
        except socket.timeout:
            pass
        print(f"===== {cmd}")
        print(clean(buf).decode("utf-8", "replace"))

    s.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())