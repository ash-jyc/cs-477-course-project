"""Runs inside MXC: start Chrome with --remote-debugging-pipe and tunnel that pipe out through the MXC proxy port.

usage: relay.py PROXY_HOST PROXY_PORT TOKEN CHROME_BINARY [CHROME_ARGS...]

The proxy port is the only network peer the container may reach. The relay opens one
`CONNECT cdp-relay.invalid:1` tunnel authenticated with the per-run TOKEN and then copies
NUL-delimited CDP messages in both directions. Standard library only (it runs under `python -I`).
"""
import os
import socket
import subprocess
import sys
import threading

TUNNEL_TARGET = "cdp-relay.invalid:1"


def _open_tunnel(host: str, port: int, token: str) -> socket.socket:
    sock = socket.create_connection((host, port))
    sock.sendall(f"CONNECT {TUNNEL_TARGET} HTTP/1.1\r\nProxy-Authorization: Bearer {token}\r\n\r\n".encode())
    response = b""
    while b"\r\n\r\n" not in response:
        chunk = sock.recv(1)
        if not chunk:
            sys.exit("proxy closed before the CDP tunnel opened")
        response += chunk
    if b" 200 " not in response.split(b"\r\n", 1)[0]:
        sys.exit(f"CDP tunnel refused: {response!r}")
    return sock


def main() -> None:
    host, port, token, *chrome = sys.argv[1:]
    to_chrome_r, to_chrome_w = os.pipe()      # Chrome reads commands on fd 3
    from_chrome_r, from_chrome_w = os.pipe()  # Chrome writes replies and events on fd 4

    def wire_fds() -> None:
        commands, replies = os.dup(to_chrome_r), os.dup(from_chrome_w)
        os.dup2(commands, 3)
        os.dup2(replies, 4)

    chrome_proc = subprocess.Popen([*chrome, "--remote-debugging-pipe"], preexec_fn=wire_fds, close_fds=False)
    os.close(to_chrome_r)
    os.close(from_chrome_w)
    sock = _open_tunnel(host, int(port), token)

    def upstream() -> None:  # Chrome -> host
        while data := os.read(from_chrome_r, 65536):
            sock.sendall(data)
        sock.shutdown(socket.SHUT_WR)

    threading.Thread(target=upstream, daemon=True).start()
    while data := sock.recv(65536):  # host -> Chrome
        os.write(to_chrome_w, data)
    os.close(to_chrome_w)
    chrome_proc.terminate()
    chrome_proc.wait(timeout=10)


if __name__ == "__main__":
    main()
