"""Guest-side stdio tunnel to this application's fixed loopback port only."""
import os
import selectors
import socket
import sys


def main():
    with socket.create_connection(('127.0.0.1', 18761), timeout=10) as connection:
        with selectors.DefaultSelector() as selector:
            selector.register(sys.stdin.buffer, selectors.EVENT_READ, 'input')
            selector.register(connection, selectors.EVENT_READ, 'reply')
            while True:
                ready = selector.select(timeout=60)
                if not ready:
                    return
                for key, _ in ready:
                    if key.data == 'input':
                        data = os.read(sys.stdin.fileno(), 65536)
                        if not data:
                            return
                        connection.sendall(data)
                    else:
                        data = connection.recv(65536)
                        if not data:
                            return
                        sys.stdout.buffer.write(data)
                        sys.stdout.buffer.flush()


if __name__ == '__main__':
    main()
